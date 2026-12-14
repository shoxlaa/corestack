# ADR-0003: Gateway API with NGINX Gateway Fabric for north-south traffic

- Status: Accepted (applied 2026-12-14)
- Date: 2026-12-14

## Context

Until now, workloads were reachable only from inside the cluster. CoreStack needs
one shared HTTP entry point for `demo-api`, and later for Grafana, ArgoCD and the
SentinelML API.

Constraints:

- The memory budget is small (see [ADR-0002](0002-namespace-resource-governance.md)).
- kind has no LoadBalancer provider, and this cluster was created without host
  port mappings for 80/443. Recreating the cluster only to add them is not justified.
- The community ingress-nginx controller is retired, so it is not a candidate.

## Decision

1. Use **Gateway API** (v1.7.0, standard channel), not the older Ingress API.
2. Use **NGINX Gateway Fabric (NGF) 2.9.2** as the implementation.
3. Run it in the `ingress` namespace with its own LimitRange and ResourceQuota.
4. Expose the data plane as a `ClusterIP` Service. Access from the Mac uses
   `kubectl port-forward`.

### Why Gateway API

It separates ownership. The platform owns the `Gateway` (ports, and which
namespaces may attach). Each application owns its `HTTPRoute`, next to its
Deployment. Ingress puts both concerns in one object and relies on
vendor-specific annotations for anything beyond basic routing.

### Alternatives considered

Only NGF was installed and measured. The other rows use default manifests and
documentation, not measurements from this cluster.

| Option | Assessment |
|---|---|
| **NGINX Gateway Fabric** | Chosen. Two small images (17.9 MB and 56.9 MB compressed), low idle usage, and NGINX is a widely used proxy, so the troubleshooting skills transfer |
| Envoy Gateway | Strong feature set. Default memory requests are 256Mi for the controller and 512Mi for each proxy, well above this budget without tuning |
| Traefik | Lightweight. A viable second choice; NGINX experience was preferred |
| Istio | A service mesh. Too heavy here and excluded by default in CLAUDE.md. Revisit only for mTLS or mesh-level traffic control |
| cloud-provider-kind | Provides Gateway API and LoadBalancer, but only for kind, and needs `sudo` on macOS. Not transferable to a real cluster |

### How it works

```mermaid
flowchart LR
  mac["curl on the Mac<br/>demo-api.localhost:8080"] -- port-forward --> nginx
  subgraph ingress
    ctl["nginx-gateway<br/>control plane"] -- config over TLS --> nginx["main-nginx<br/>data plane"]
    gw["Gateway main"] -.-> ctl
  end
  subgraph apps
    route["HTTPRoute demo-api"] -.-> ctl
    nginx --> p1["demo-api pod"]
    nginx --> p2["demo-api pod"]
  end
```

- NGF creates one data plane Deployment and Service per `Gateway`
  (`main` → `main-nginx`). They are not in Git because the controller owns them.
- NGINX sends traffic **directly to pod IPs**, taken from EndpointSlices. It does
  not go through the Service ClusterIP or the kube-proxy rules.

### Changes to the upstream manifests

Upstream files are vendored unmodified with checksums. Kustomize patches apply:

- namespace `nginx-gateway` → `ingress`;
- explicit resources: requests 50m/64Mi for both components, memory limits 256Mi
  (control plane) and 128Mi (NGINX);
- data plane Service type `LoadBalancer` → `ClusterIP`;
- `--product-telemetry-disable`. Upstream collects product telemetry for the
  vendor by default.

### Budget

| | requests.cpu | requests.memory | limits.memory | pods |
|---|---|---|---|---|
| `ingress` quota | 300m | 384Mi | 1280Mi | 6 |
| Used (controller + one data plane pod) | 100m | 128Mi | 512Mi | 2 |

The quota leaves room for rolling updates and the certificate Job. Project
namespaces now reserve up to 5248Mi of memory requests out of ~5.7 GiB, and
7.75 GiB of memory limits, so the overcommit accepted in ADR-0002 grows.

The NGINX pod counts 256Mi against the quota, not 128Mi: its init container has
no explicit resources, so LimitRange gives it the 256Mi default, and Kubernetes
uses the larger of the two.

## Consequences

- Installation order matters: Gateway API CRDs, then NGF CRDs, then NGF.
- The CRDs need `kubectl apply --server-side`. Client-side apply fails because the
  `last-applied-configuration` annotation would exceed 262144 bytes.
- The certificate Job is deleted 30 s after it finishes, so `kubectl diff` always
  shows it as missing and every apply runs it again. ArgoCD will need to handle
  this in Phase 5.
- `Programmed=True` on a Gateway does not prove that it serves traffic. It was
  reported 65 s before the data plane pod became Ready, while the image was still
  being pulled. Check the pod and send a real request.
- There is one data plane replica, so it is a single point of failure.
- HTTP only. TLS is not configured.
- Any namespace labelled `app.kubernetes.io/part-of=corestack` may attach routes,
  for any hostname. Tighten this in Phase 12.
- `port-forward` is a development tunnel to a single pod. It is not suitable for
  load tests. Run k6 inside the cluster.

## Verification (2026-12-14)

| Check | Result |
|---|---|
| GatewayClass `nginx` | `Accepted`, `SupportedVersion`, `ResolvedRefs`: all `True` |
| HTTPRoute `apps/demo-api` | `Accepted` and `ResolvedRefs` `True`; `attachedRoutes` 1 |
| `GET demo-api.localhost:8080/` | 200 with JSON from `demo-api` |
| `GET localhost:8080/` (no matching hostname) | 404 HTML from NGINX; the request is absent from the application logs |
| `GET demo-api.localhost:8080/nope` | 404 JSON from the application |
| 40 requests | 22 / 18 across the two pods |
| Usage shortly after light traffic | control plane 6m CPU / 32Mi, NGINX 16m CPU / 41Mi |
