# Incident 2026-12-15/17: field ownership conflicts while moving `demo-api` to Helm

| | |
|---|---|
| Date | 2026-12-15 to 2026-12-17 |
| Type | Real problems found during a planned migration (not injected) |
| Severity | Lab only, no real users; no request failed |
| Affected | Helm release `apps/demo-api` (Deployment, ConfigMap, Service, HTTPRoute) |
| Status | Resolved |

This is a blameless report. The problems were not planned. They came up while
handing `demo-api`, created with `kubectl apply`, over to a Helm release.

## Summary

Helm 4 applies objects with **server-side apply** (SSA). Every field has a
recorded owner (`managedFields`). The `demo-api` objects were owned by
`kubectl-client-side-apply`. That caused three separate problems:

1. **Install failed on the HTTPRoute.** Its `parentRefs` and `rules` lists are
   `atomic` in the CRD, and the live lists contain CRD defaults (`group`, `kind`,
   `weight`) that the chart does not set. Different values with a different owner
   mean a conflict.
2. **An upgrade was applied halfway.** Fields with the same value had become
   co-owned by Helm and kubectl. The first change of a ConfigMap value conflicted.
   The upgrade failed on the ConfigMap, but the Deployment, with the new config
   checksum, was applied. The pods rolled for a config they never received.
3. **The first cleanup attempt failed the same way.** Clearing `managedFields`
   makes the API server assign all existing fields to `before-first-apply`, which
   conflicts exactly like the original owner.

No request failed at any point. Pods were never all down.

## Timeline (UTC)

| Time | Event |
|---|---|
| 12-15 11:51:38 | `helm install --take-ownership` → failed: conflict on HTTPRoute `.spec.parentRefs`, `.spec.rules` with `kubectl-client-side-apply`. Revision 1 `failed`. ConfigMap, Service and Deployment were already taken over; pods unchanged |
| 12-15 11:54:15 | `helm upgrade --take-ownership --force-conflicts` → revision 2 `deployed`. Pods and ReplicaSet unchanged (no restart) |
| 12-15 12:17:40 | Revision 3: `checksum/config` annotation added to the pod template → one planned rollout |
| 12-15 12:23:53 | Revision 4 (`--set faults.latencyMs=300`) → failed: conflict on ConfigMap `.data.FAULT_LATENCY_MS`. **Deployment was updated anyway**: checksum for 300 ms, pods rolled, ConfigMap still `"0"`, latency unchanged |
| 12-17 ~08:00 | Cluster unreachable (`connection refused` on the API port): Docker Desktop had not started after a Mac reboot. Started manually; the kind node came back by itself |
| 12-17 08:04:58 | `helm rollback demo-api 3` → revision 5. Checksum and ConfigMap consistent again |
| 12-17 08:05:51 | Revision 6, `latencyMs=300` with `--force-conflicts`. Measured 314–323 ms (baseline 4–18 ms) |
| 12-17 08:08:18 | `helm rollback demo-api` → revision 7 (rollback to 5, 0 ms) |
| 12-17 08:17:42 | `helm rollback demo-api` repeated → revision 8 = **rollback to 6, 300 ms back** for 26 s |
| 12-17 08:18:08 | `helm rollback demo-api 7` → revision 9. Measured 6–13 ms |
| 12-17 11:24:52 | Cleanup attempt: removed `last-applied-configuration`, cleared `managedFields`, upgraded → revision 10 failed: conflict with `before-first-apply` on the HTTPRoute |
| 12-17 11:25:07 | `--force-conflicts` → revision 11; then removed the `before-first-apply` entry from each object. Only `helm` owns the fields. Pods unchanged |

## Root cause

- Ownership moved from client-side apply to server-side apply without cleaning
  up the old owner. Fields with equal values became **co-owned**, so the first
  change to each of them conflicted.
- Atomic lists in the Gateway API CRDs are compared as a whole, including
  server-side defaults. The chart omits the defaults, so its lists never equal the
  live ones.
- Helm does not apply a release atomically. Objects are applied one by one, and
  a failure leaves earlier objects changed.

## Resolution

1. `--force-conflicts` for the conflicting fields.
2. Removed the leftover owner entry from `managedFields` with a JSON patch
   (`test` + `remove` on the exact index), keeping the `helm` entry.
3. Verified with `kubectl diff --server-side --field-manager=helm` that changing
   replicas, a ConfigMap value and the hostname no longer conflicts.
4. Removed `kubernetes/apps/demo-api/` from Git so nobody re-applies it with
   `kubectl apply -k` and creates a second owner again.

Evidence (`managedFields` before the cleanup) was saved before changing the
objects. Lesson from the 2026-12-14 incident applied.

## Gaps found

| Gap | Effect |
|---|---|
| `helm install --dry-run=server` passed | It did not detect the SSA conflict. Dry run is not a guarantee |
| `failed` release status | Hides a partial apply: the Deployment had changed |
| `checksum/config` | Describes the desired config, not the config the pods loaded |
| `helm rollback` without a revision | Means "the revision before the current one"; repeating it undoes the rollback |
| Bare `helm install` (12-15) | Used the current kubeconfig context; it happened to be `kind-corestack-lab` |

## Action items

| Action | Status |
|---|---|
| `hcs` alias, recorded in `CLAUDE.md` next to `kcs` | Done 2026-12-15 |
| Chart README: always name the revision in a rollback; check objects after a failed upgrade | Done |
| Consider `--rollback-on-failure` for upgrades | Phase 5 (ArgoCD will own sync and retries) |
| Alert on Deployment generation changes without a successful release | Phase 6 |

## Lessons

- Moving objects between tools is a change of **field ownership**, not only of
  labels. Look at `managedFields` before and after.
- After a failed Helm upgrade, inspect the objects (`get -o yaml`, ReplicaSets),
  not just `helm status`.
- Return to the last consistent revision first, then repeat the change. Repeating
  the failed upgrade would have updated the ConfigMap without rolling the pods,
  because the checksum was already in place.
- During an incident: `helm history` first, then `rollback <revision>`.
