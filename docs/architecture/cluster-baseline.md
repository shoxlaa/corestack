# CoreStack cluster baseline

State of the local CoreStack cluster, first verified at the end of Phase 1
(2026-12-10) and updated on 2026-12-14 with the Phase 2 workloads and gateway. This document describes what is **built and running**.
For plans, see the roadmap in [CLAUDE.md](../../CLAUDE.md). For history, see
[PROJECT-STATUS.md](../PROJECT-STATUS.md).

## 1. Where the cluster runs

```mermaid
flowchart TB
  subgraph Mac["Mac, Apple Silicon, 16 GB"]
    kubectl["kubectl / kcs"]
    subgraph VM["Docker Desktop VM: 10 CPU, 7.75 GiB"]
      pos["Personal OS containers (unrelated)"]
      subgraph Net["docker network 'kind' 172.19.0.0/16"]
        node["kind node corestack-lab-control-plane<br/>172.19.0.2, Kubernetes v1.37.0"]
      end
    end
  end
  kubectl -- "127.0.0.1:51818 → :6443" --> node
```

| Item | Value |
|---|---|
| Cluster | kind `corestack-lab`, single control-plane node, arm64 |
| Kubernetes | v1.37.0, containerd 2.3.4 |
| API access | `https://127.0.0.1:51818` (Docker port mapping to node `:6443`) |
| Kubeconfig | `~/.kube/corestack/config`, context `kind-corestack-lab`. See [ADR-0001](../decisions/0001-dual-kubeconfig-model.md) |
| Shared host | Docker VM is shared with unrelated containers. The node reports the whole VM as allocatable |

## 2. Networking

| Layer | Implementation | Value |
|---|---|---|
| Node network | Docker bridge `kind` | Node IP `172.19.0.2` |
| Pod network (CNI) | kindnet | Cluster CIDR `10.244.0.0/16`; node podCIDR `10.244.0.0/24`; one veth pair per pod |
| Service network | kube-proxy, mode `iptables` | Service CIDR `10.96.0.0/16` |
| DNS | CoreDNS (2 replicas) | `kube-dns` at `10.96.0.10`; zone `cluster.local`; upstream via the Docker VM resolver |

Key properties, verified on the live cluster:

- **A ClusterIP is not bound to any interface, and no process listens on it.**
  kube-proxy programs iptables NAT rules:
  `KUBE-SERVICES → KUBE-SVC-* (random choice) → KUBE-SEP-* (DNAT to pod IP:targetPort)`.
  `ping` to a ClusterIP never answers. Test the real port instead.
- **Load balancing is random**, using the `statistic --mode random` probability
  1/N per endpoint. It is not round-robin.
- **Pod DNS** uses `search <ns>.svc.cluster.local svc.cluster.local cluster.local`
  and `ndots:5`. Short names resolve within the pod's own namespace.
- **A Service with zero endpoints rejects connections** (`Connection refused`).
  See [the incident report](../incident-reports/2026-12-10-netcheck-empty-endpoints.md).

### North-south traffic

```
Mac :8080 → port-forward → main-nginx pod (ingress) → demo-api pod :8000 (apps)
```

- `Gateway/main` in `ingress` listens on HTTP port 80. Namespaces labelled
  `app.kubernetes.io/part-of=corestack` may attach routes.
- `HTTPRoute/demo-api` in `apps` matches the hostname `demo-api.localhost`.
- `HTTPRoute/demo-api` in `apps-dev` matches the hostname `demo-api-dev.localhost`.
- NGINX sends traffic directly to pod IPs, not to the Service ClusterIP.
- Design and trade-offs: [ADR-0003](../decisions/0003-gateway-api-nginx-gateway-fabric.md).

## 3. Namespaces and resource governance

| Namespace | Purpose | requests CPU / memory | limits memory | Pods | Storage |
|---|---|---|---|---|---|
| `system` | Shared platform services | 1500m / 1536Mi | 2Gi | 15 | 6Gi (5 PVCs) |
| `apps` | Application workloads, SentinelML | 1500m / 1Gi | 1536Mi | 20 | 2Gi (3 PVCs) |
| `apps-dev` | Dev environment of application workloads | 300m / 256Mi | 512Mi | 4 | none |
| `monitoring` | Observability stack | 1 / 1536Mi | 2Gi | 15 | 5Gi (3 PVCs) |
| `gitops` | ArgoCD | 500m / 768Mi | 1Gi | 10 | 1Gi (1 PVC) |
| `ingress` | North-south traffic entry | 300m / 384Mi | 1280Mi | 6 | none |

- Every project namespace has a `LimitRange/container-defaults`:
  - default request: 50m CPU, 64Mi memory;
  - default memory limit: 256Mi;
  - maximum 1Gi memory per container.
- There are no CPU limits by default.
- Sizing rationale: [ADR-0002](../decisions/0002-namespace-resource-governance.md);
  `ingress` in [ADR-0003](../decisions/0003-gateway-api-nginx-gateway-fabric.md);
  `apps-dev` in the ADR-0002 update of 2026-12-18.
- Manifests: [`kubernetes/namespaces/`](../../kubernetes/namespaces/) and
  [`kubernetes/resource-governance/`](../../kubernetes/resource-governance/)
  (a shared Kustomize `base/` with the LimitRange, plus one directory per namespace
  with its quota and PVC limit).

`kube-system` and `local-path-storage` are intentionally not covered.

## 4. Platform components

| Component | Namespace | Source | Notes |
|---|---|---|---|
| metrics-server v0.9.1 | `kube-system` | [`kubernetes/platform/metrics-server/`](../../kubernetes/platform/metrics-server/) | Vendored upstream manifest + kind patch `--kubelet-insecure-tls` |
| Gateway API CRDs v1.7.0 | cluster-scoped | [`kubernetes/platform/gateway-api/`](../../kubernetes/platform/gateway-api/) | Standard channel, vendored |
| NGINX Gateway Fabric 2.9.2 | `ingress` | [`kubernetes/platform/nginx-gateway-fabric/`](../../kubernetes/platform/nginx-gateway-fabric/) | Vendored upstream manifest + patches; GatewayClass `nginx` |
| Gateway `main` | `ingress` | [`kubernetes/platform/gateway/`](../../kubernetes/platform/gateway/) | NGF creates the `main-nginx` Deployment and Service for it |
| local-path-provisioner | `local-path-storage` | kind default | StorageClass `standard` (default), RWO only, `WaitForFirstConsumer`, `Delete`. Requested size is not enforced |
| CoreDNS, kube-proxy, kindnet | `kube-system` | kind default | |

## 5. Workloads

| Workload | Namespace | Source | Purpose |
|---|---|---|---|
| `netcheck` (2 replicas + ClusterIP Service) | `apps` | [`kubernetes/tests/network-smoke/`](../../kubernetes/tests/network-smoke/) | Network smoke test: DNS, Service load balancing, endpoints |
| `demo-api` (2 replicas, Service, HTTPRoute) | `apps` | Helm release `demo-api` from [`helm/demo-api/`](../../helm/demo-api/) (since 2026-12-15; before that `kubectl apply -k`) | Demo workload with fault injection for SentinelML |
| `demo-api` (1 replica, Service, HTTPRoute) | `apps-dev` | Same chart with [`values-dev.yaml`](../../helm/demo-api/values-dev.yaml) (since 2026-12-22) | Dev environment of the same workload |

Both `demo-api` releases use chart 0.3.0 (since 2026-12-24). Pods are selected
by `app.kubernetes.io/name` and `app.kubernetes.io/instance`, so another release
of the chart in the same namespace does not join the Service. See the
[incident report](../incident-reports/2026-12-22-demo-api-shared-selector.md).
Which tool manages what: [ADR-0004](../decisions/0004-helm-for-apps-kustomize-for-platform.md).

## 6. Measured baseline

| Metric | 2026-12-10 (idle, `netcheck` only) | 2026-12-14 (after light traffic, with `demo-api` and NGF) |
|---|---|---|
| Node usage (`kubectl top nodes`) | 190m CPU, 816Mi memory | 220m CPU, 1266Mi memory (15%) |
| kind node container (`docker stats`) | 815 MiB of 7.75 GiB | 1.24 GiB of 7.75 GiB |
| Sum of pod memory (`kubectl top pods -A`) | not recorded | 872Mi |
| NGF control plane / NGINX | not installed | 32Mi / 41Mi |

## 7. How to verify this baseline

```bash
alias kcs='kubectl --kubeconfig ~/.kube/corestack/config --context kind-corestack-lab'
alias hcs='helm --kubeconfig ~/.kube/corestack/config --kube-context kind-corestack-lab'

kcs get nodes                                   # 1 node, Ready
kcs get ns -l app.kubernetes.io/part-of=corestack
kcs get quota,limitrange -A
kcs get apiservice v1beta1.metrics.k8s.io       # AVAILABLE True
kcs top nodes
kcs -n apps get po,svc,endpointslices -o wide   # netcheck: 2 endpoints
kcs -n ingress get gateway,po                   # main PROGRAMMED True, main-nginx 1/1
kcs -n apps get httproute

# End to end (port-forward keeps running, use a second terminal for curl):
kcs -n ingress port-forward svc/main-nginx 8080:80
curl -i http://demo-api.localhost:8080/         # 200, "Server: nginx"
curl -s http://demo-api-dev.localhost:8080/chaos   # "pod": an apps-dev pod

# No drift between Git and the cluster (exit code 0):
kcs diff -f kubernetes/namespaces/namespaces.yaml
kcs diff -k kubernetes/resource-governance
kcs diff -k kubernetes/platform/metrics-server
kcs diff -f kubernetes/tests/network-smoke/netcheck.yaml
kcs diff -f kubernetes/platform/gateway/gateway.yaml
helm template demo-api helm/demo-api -n apps | kcs diff -f -
hcs -n apps status demo-api                     # STATUS: deployed
helm template demo-api helm/demo-api -n apps-dev -f helm/demo-api/values-dev.yaml | kcs diff -f -
```

## 8. Known limitations

- **Single node.** Scheduling, affinity, node failure and multi-node RWO volume
  behaviour cannot be demonstrated.
- **Version skew.** kubectl v1.34 against server v1.37 is outside the supported
  ±1 minor skew.
- **Kubelet TLS.** metrics-server does not verify kubelet TLS (kind limitation).
- **No API audit logging, no NetworkPolicies, no RBAC beyond defaults.**
- **No automated drift detection.** Changes are applied manually with
  `kubectl apply`. GitOps arrives in Phase 5.
- **One entry point, plain HTTP.** The gateway has a single NGINX replica and no
  TLS. Access from the Mac needs `port-forward`.
- **Storage.** local-path volumes live inside the Docker disk image. Requested
  sizes are not enforced, and host disk is limited.
