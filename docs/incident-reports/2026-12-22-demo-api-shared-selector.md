# Incident 2026-12-22/24: a second release of `demo-api` took traffic from the first

| | |
|---|---|
| Date | 2026-12-22 to 2026-12-24 |
| Type | **Injected exercise** (Phase 3 step 5); the chart bug it exposed is real |
| Severity | Lab only, no real users. `apps`: about 1 in 3 requests returned 500. `apps-dev`: 503 for every request during the fix rehearsal |
| Affected | Service `apps/demo-api`, and later Service `apps-dev/demo-api` |
| Status | Resolved. Chart 0.3.0 makes the selector unique per release |

This is a blameless report. The fault was injected on purpose: a second release
of the same chart, with every request failing, was installed next to the
production release. The goal was to see what a shared selector does, then fix
the chart without downtime.

## Summary

The `demo-api` chart selected its pods only by `app.kubernetes.io/name`. Every
release of the chart sets the same value. So a second release in the same
namespace (`demo-api-canary`, `faults.errorRate=1`, route disabled) put its pod
into the **existing** Service `demo-api`. The canary had no route of its own,
but it still received a third of the production traffic and answered 500.

The fix adds `app.kubernetes.io/instance: {{ .Release.Name }}` to the selector.
The Deployment selector is immutable, so a plain `helm upgrade` fails halfway
and leaves the Service with no endpoints. A four-step procedure with an orphan
delete was rehearsed on `apps-dev`, then used on `apps`. A probe recorded
**2274 of 2274** requests with 200 during the migration and the verification.

## Timeline (UTC)

| Time | Event |
|---|---|
| 12-22 11:49 | Baseline: 60/60 `GET /chaos` → 200 |
| 12-22 11:50:31 | **Injected:** `helm install demo-api-canary` in `apps` with `replicaCount=1`, `faults.errorRate=1`, `route.enabled=false` |
| 12-22 ~11:52 | Measured 46/60 → 200, 14 non-200 |
| 12-22 | Investigation: `repeat 20 curl` → 9/20 → 500. EndpointSlices of **both** Services `demo-api` and `demo-api-canary` list the same 3 IPs (`.20`, `.21`, `.23`). `.23` is pod `demo-api-canary-…-s262p`. `helm list` shows two releases; `helm get values` shows `errorRate: 1`. Both Deployments have the selector `app.kubernetes.io/name=demo-api` |
| 12-23 04:04:50 | **Mitigation:** `helm uninstall demo-api-canary`. Endpoints back to `.20`, `.21`; 60/60 → 200 at 04:05 |
| 12-23 04:12:29 | Fix rehearsal in `apps-dev`, naive path: `helm upgrade` with chart 0.3.0 → revision 2 `failed`: `spec.selector ... field is immutable`. The Service had already received the new selector |
| 12-23 04:14 | `apps-dev`: EndpointSlice `<unset>`, `curl` → **503** from NGINX. Left broken on purpose while the cause was analysed |
| 12-23 05:56 | `apps-dev`: pod labelled with `instance=demo-api` → endpoint back, 200 |
| 12-23 05:58 | `apps-dev`: `kubectl delete deploy demo-api --cascade=orphan`. ReplicaSet and pod stay, endpoint stays |
| 12-24 07:38:20 | `apps-dev`: `helm upgrade` → revision 3 `deployed`. New ReplicaSet next to the orphan, 2 endpoints during the overlap |
| 12-24 07:39:40 | `apps-dev`: orphan ReplicaSet deleted → 1 endpoint, 10/10 → 200, drift check exit 0 |
| 12-24 07:43:23 | `apps` step 1: both pods labelled with `instance=demo-api` (before the clean probe, see below) |
| 12-24 07:43:52 | Probe started: `GET demo-api.localhost/chaos` every 0.25 s |
| 12-24 07:47:45 | `apps` step 2: Deployment deleted with `--cascade=orphan`. 3 ReplicaSets orphaned (1 active, 2 history with 0 replicas) |
| 12-24 07:48:46 | `apps` step 3: `helm upgrade` → revision 12 `deployed`. 4 endpoints during the overlap |
| 12-24 ~07:50 | `apps` step 4: the 3 orphan ReplicaSets deleted → 2 endpoints (`.25`, `.26`). Drift check exit 0 for `apps` and `apps-dev` |
| 12-24 07:54:20 | **Proof:** the same canary installed again. Its pod (`.27`) is only in Service `demo-api-canary`. Service `demo-api` keeps `.25`, `.26`. Probe: 0 errors |
| 12-24 07:54:58 | Canary uninstalled. Probe stopped at 07:55:07: **2274/2274 → 200** |

## Root cause

- The chart's selector labels were not unique per release: only
  `app.kubernetes.io/name`, which is the chart name. A Service selects **pods**
  by labels in its namespace. It does not know which release or Deployment
  created them.
- `helm install` of a second release had no reason to fail: the object names
  differ (`demo-api` and `demo-api-canary`). The collision is only in the label
  selectors.

Disabling the canary's route did not isolate it. The route decides which
**Service** gets the traffic, and the Service decides which **pods** get it.

## Why the naive fix caused an outage

1. Helm applies objects in order: ConfigMap → Service → Deployment → HTTPRoute.
2. The Service selector is mutable, so it changed to `name` + `instance`.
3. The Deployment `spec.selector` is immutable, so the upgrade failed there.
4. The running pods had no `instance` label. The new Service selector matched
   nothing: 0 endpoints. NGINX answered 503 (the route matched, but the backend
   had no endpoints).

The release showed revision 2 `failed` while revision 1 was still the
`deployed` one. The status did not say that one object of the release was
already changed. This is the same partial-apply behaviour as in the
[2026-12-15 incident](2026-12-15-demo-api-helm-adoption-conflicts.md).

## Resolution: changing an immutable selector without downtime

| Step | Command (CoreStack aliases) | Why it keeps traffic |
|---|---|---|
| 1 | `kcs -n <ns> label po -l app.kubernetes.io/name=demo-api app.kubernetes.io/instance=demo-api` | Existing pods match both the old and the new Service selector |
| 2 | `kcs -n <ns> delete deploy demo-api --cascade=orphan` | ReplicaSets and pods are not deleted; they lose their `ownerReferences` |
| 3 | `hcs -n <ns> upgrade demo-api helm/demo-api [-f values-<env>.yaml]` | New Deployment with the new selector. It does not adopt the old ReplicaSets, which lack the `instance` label. The new pods are added next to the old ones |
| 4 | `kcs -n <ns> delete rs <old ReplicaSets>` | Only after the new pods are Ready. Includes history ReplicaSets with 0 replicas |

Between steps 2 and 3 the namespace has no Deployment. If a pod dies in that
window, nothing recreates it. Keep the window short.

## Measurements

| Window | Result |
|---|---|
| Baseline, 12-22 11:49 | 60/60 → 200 |
| Canary active, 12-22 | 46/60 → 200 (23 % failed); 9/20 in a second sample |
| After mitigation, 12-23 04:05 | 60/60 → 200 |
| `apps` migration and proof, 12-24 07:43:52–07:55:07 | **2274/2274 → 200** at 4 requests/s |

Limits of the measurement:

- Step 1 in `apps` (07:43:23) happened before the clean probe started. An earlier
  probe was running, but it went through the user's port-forward. It recorded 18
  `000` results when that port-forward was stopped by hand. Those are failures
  of the measuring tool, not of the service. The probe was restarted on its own
  port-forward. Labelling pods does not restart them or change their readiness.
- Deleting the old ReplicaSets terminates pods while NGINX is still updating its
  upstreams. No errors were seen at 4 requests/s. That is not proof that the race
  cannot happen at higher load.
- The `apps-dev` outage (04:12–05:56) was long because it was kept for analysis.
  It does not show how fast the fix can be applied.

## Gaps found

| Gap | Effect |
|---|---|
| Selector without `instance` | Any second release of the chart in a namespace joins the first release's Service |
| `route.enabled=false` | Looked like isolation, but only removes the route; the Service still selects the pods |
| Immutable Deployment selector | A chart change to selector labels breaks a plain `helm upgrade` |
| Partial apply on a failed upgrade | Service changed, Deployment not: 0 endpoints, release status `failed` |
| No alert on endpoint count or 5xx rate | The errors were found only by running `curl` |

## Action items

| Action | Status |
|---|---|
| Add `app.kubernetes.io/instance` to the chart's selector labels; chart 0.3.0 | Done 2026-12-24 |
| Migrate `apps-dev` and `apps` with the orphan procedure | Done 2026-12-24 |
| Chart README: selector change procedure | Done 2026-12-24 |
| Render test in CI: two releases in one namespace must not select each other's pods | Phase 4 |
| Alert on 5xx rate and on a Service with 0 endpoints | Phase 6 |
| `helm upgrade --rollback-on-failure` or ArgoCD sync retries | Phase 5 |

## Lessons

- A selector is a contract between the Service and the pods. Make it unique per
  release from the first version of a chart. Changing it later is expensive.
- When half the requests fail, look at the endpoints first. An error that comes
  and goes means some backends are bad. A wrong port or route fails every request.
- Rehearse a risky change in the dev environment first. The naive upgrade there
  showed the outage before it could happen in `apps`.
- Measure with your own tools. A probe that depends on a terminal tab measures
  the tab.
