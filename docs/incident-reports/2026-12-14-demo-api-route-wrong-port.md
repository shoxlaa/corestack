# Incident 2026-12-14: `demo-api` returned HTTP 500 through the gateway (wrong backend port)

| | |
|---|---|
| Date | 2026-12-14 |
| Type | Injected fault (training exercise / game day) |
| Severity | Lab only, no real users |
| Affected | `HTTPRoute apps/demo-api`, all requests through `Gateway ingress/main` |
| Status | Resolved |

This is a blameless report. The fault was injected on purpose so the incident
response could be practised. It reproduces a common real-world mistake.

## Summary

Every request to `demo-api.localhost` returned `500 Internal Server Error`. The
application was healthy the whole time and never received the requests.

The `HTTPRoute` had been changed by hand, outside Git. Its backend port was set to
`8000` (the container port) instead of `80` (the Service port). NGINX Gateway
Fabric could not resolve the backend, so NGINX answered 500 itself. The fix was to
re-apply the manifest from Git.

## Impact

- All external requests to `demo-api` failed for about 48 minutes
  (10:40:01–11:28:16 UTC). The duration reflects the pace of a guided exercise.
- The Service and the pods were not changed. The in-cluster path through the
  Service was not tested during the incident.

## Timeline (UTC)

| Time | Event |
|---|---|
| 07:52:52 | `HTTPRoute` created from Git, traffic OK |
| 10:40:01 | Backend port changed imperatively (`kubectl patch`) to `8000` |
| 10:40:02 | Route status: `ResolvedRefs=False`, reason `BackendNotFound` |
| 11:03:02 | Reported: `curl` returns 500 with an NGINX HTML body |
| — | Diagnosis: response body → pods → EndpointSlice → HTTPRoute status |
| 11:28:16 | Fix: `kubectl apply -k kubernetes/apps/demo-api` → `httproute configured`, everything else `unchanged` |
| 11:28:25 | Verified: `curl` returns 200 with JSON from `demo-api` |

## Diagnosis path

1. **Who answered?** The 500 had an HTML body signed `nginx`. `demo-api` answers in
   JSON, so the error came from the gateway, not from the application. It also
   proved that the tunnel and NGINX worked and that the hostname matched a route:
   an unknown hostname gets 404.
2. **Pods.** `kubectl get po`: both `demo-api` pods were Running and Ready, with no
   restarts.
3. **Service → endpoints.** `kubectl get endpointslices`: two endpoints on port
   8000. The Service was healthy.
4. **HTTPRoute.** `kubectl describe httproute` named the cause:
   `No matching port for Service demo-api and port 8000`.

## Root cause

An imperative change to a live object bypassed Git and confused two ports:

| Port | Belongs to | Used in |
|---|---|---|
| 80 | Service `demo-api` (`port`) | `HTTPRoute` `backendRefs` |
| 8000 | Container (`targetPort`) | Service and EndpointSlice |

The API server accepted the change because it does not check that the referenced
Service has that port. Only the gateway controller finds out, and it reports the
problem in the route status.

The route had been applied from Git with port 80: the
`last-applied-configuration` annotation still said `80` while the live object
said `8000`. That showed the change had not come from `kubectl apply`.

## Resolution

`kubectl diff` showed that the port was the only difference from Git, so
`kubectl apply` was safe to run. No pods were restarted.

## Gaps found

- **No detection.** The route reported `ResolvedRefs=False` one second after the
  change, but nothing watches that status. The problem surfaced only through a user
  report, 23 minutes later.
- **The controller log was silent.** At the default log level it contained no
  message about the broken route. The route status was the only signal.
- **Evidence was lost again.** The fix overwrote `managedFields`, which had held the
  tool and time of the manual change. The previous incident had the same gap. The
  injection time in this report comes from the exercise log.
- **No drift detection.** This is the second incident caused by a manual change that
  diverged from Git.

## Action items

| Action | Addresses | Phase |
|---|---|---|
| Save the live object before fixing it: `kubectl get <object> -o yaml --show-managed-fields > evidence.yaml` | Lost evidence | Now — incident procedure |
| ArgoCD with self-heal: detect and revert manual drift from Git | Drift, root cause | 5 — GitOps |
| Alert on HTTPRoutes with `ResolvedRefs=False` and on the gateway 5xx rate | Detection | 6 — Observability |
| Restrict write access to routes in project namespaces (RBAC) | Root cause | 12 — Security |

## Lessons

- A 500 does not always mean the application failed. Check who produced the
  response before reading application code.
- The response format rules out half of the path: HTML from NGINX points to
  routing, JSON points to the application.
- `HTTPRoute` refers to the Service port, not the container port.
- Read `status.conditions` early. The controller had already written down the
  cause.
