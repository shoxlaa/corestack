# Incident 2026-12-10: `netcheck` Service refused all connections (empty endpoints)

| | |
|---|---|
| Date | 2026-12-10 |
| Type | Injected fault (training exercise / game day) |
| Severity | Lab only, no real users |
| Affected | Service `apps/netcheck` |
| Status | Resolved |

This is a blameless report. The fault was injected on purpose so the incident
response could be practised. It reproduces a common real-world failure.

## Summary

Clients in the `apps` namespace could not reach the `netcheck` Service:

```
wget: can't connect to remote host (10.96.76.143): Connection refused
```

The `netcheck` pods were Running and Ready the whole time. The Service selector
had been changed by hand, outside Git, to a misspelled label
(`app.kubernetes.io/name: net-check` instead of `netcheck`). No pod matched the
selector, the Service had no endpoints, and kube-proxy rejected the connections.
The fix was to re-apply the manifest from Git.

## Impact

- Every request to `netcheck` (`10.96.76.143:80`) failed immediately with
  `Connection refused`.
- No other Service was affected.
- Duration was not measured. See "Gaps found" below.

## Timeline (UTC)

| Time | Event |
|---|---|
| ~05:47 | `netcheck` Deployment and Service created from Git. 2 endpoints, traffic OK |
| not recorded | Service selector changed imperatively (`kubectl patch`) to `net-check` |
| not recorded | Reported: `wget netcheck` returns `Connection refused` |
| — | Diagnosis: pods Running/Ready → Service has no endpoints → `SELECTOR` (`net-check`) ≠ pod `LABELS` (`netcheck`) |
| 06:42:07 | Fix: `kubectl apply -f kubernetes/tests/network-smoke/netcheck.yaml` → `deployment unchanged`, `service configured` |
| 06:43 | Verified: endpoints `10.244.0.8`, `10.244.0.9` back; `kubectl diff` clean; `wget netcheck` returns `hello from …` |

## Diagnosis path

The investigation followed the request path from the outside in.

1. **DNS.** The error already contained the ClusterIP `10.96.76.143`. Name
   resolution worked, so DNS was ruled out.
2. **Pods.** `kubectl get po -o wide`: both pods were Running and Ready. The
   backends were healthy.
3. **Service → endpoints.** `kubectl get svc,endpointslices`: the Service had no
   endpoints.
4. **Why empty?** Endpoints are derived from the Service selector, not written by
   hand. `kubectl get svc -o wide` (`SELECTOR`) compared with
   `kubectl get po --show-labels` showed `net-check` vs `netcheck`.

`Connection refused` on a ClusterIP is the signature of a Service with zero
endpoints. kube-proxy installs a reject rule for such Services. A timeout would
instead point to network or pod problems.

## Root cause

An imperative change was made to a live object, bypassing Git. It introduced a
selector typo. Nothing validates that a Service selector matches any pod: an
empty selector match is a valid state for the API server.

## Resolution

The desired state was restored from Git with `kubectl apply`. The Service was
deliberately **not** patched by hand a second time:

- Git holds the reviewed manifest, so applying it removes all drift at once.
- `kubectl diff` before and after shows exactly what drifted.
- Pod labels were not changed to match the typo. The labels are owned by the
  Deployment, which would recreate pods with the original labels.

## Gaps found

- **No audit trail.** The time and author of the manual change could not be
  recovered. The fix overwrote the Service's `managedFields`, and the kind
  cluster has no API audit logging enabled.
- **No detection.** Nothing alerted on a Service with zero endpoints. The
  problem surfaced only through a user report.
- **No drift detection.** The live object silently diverged from Git.

## Action items

| Action | Addresses | Phase |
|---|---|---|
| ArgoCD with self-heal: detect and revert manual drift from Git | Drift, root cause | 5 — GitOps |
| Alert when a Service has zero ready endpoints (kube-state-metrics + Alertmanager) | Detection | 6 — Observability |
| Restrict write access to Services in project namespaces (RBAC); changes only through Git | Root cause | 12 — Security |
| Evaluate API server audit logging for the kind cluster | Audit trail | 12 — Security |

## Lessons

- Empty endpoints with healthy pods almost always mean the selector and labels
  do not match.
- `ping` to a ClusterIP proves nothing. Test the real port and check the
  endpoints instead.
- Fix forward from the source of truth (Git), not with another manual edit.
