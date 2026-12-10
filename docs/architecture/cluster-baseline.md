# CoreStack cluster baseline (end of Phase 1)

State of the local CoreStack cluster after Phase 1 (Kubernetes Foundation),
verified on 2026-12-10. This document describes what is **built and running**.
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

## 3. Namespaces and resource governance

| Namespace | Purpose | requests CPU / memory | limits memory | Pods | Storage |
|---|---|---|---|---|---|
| `system` | Shared platform services | 1500m / 1536Mi | 2Gi | 15 | 6Gi (5 PVCs) |
| `apps` | Application workloads, SentinelML | 1500m / 1Gi | 1536Mi | 20 | 2Gi (3 PVCs) |
| `monitoring` | Observability stack | 1 / 1536Mi | 2Gi | 15 | 5Gi (3 PVCs) |
| `gitops` | ArgoCD | 500m / 768Mi | 1Gi | 10 | 1Gi (1 PVC) |

- Every project namespace has a `LimitRange/container-defaults`:
  - default request: 50m CPU, 64Mi memory;
  - default memory limit: 256Mi;
  - maximum 1Gi memory per container.
- There are no CPU limits by default.
- Sizing rationale: [ADR-0002](../decisions/0002-namespace-resource-governance.md).
- Manifests: [`kubernetes/namespaces/`](../../kubernetes/namespaces/) and
  [`kubernetes/resource-governance/`](../../kubernetes/resource-governance/).

`kube-system`, `local-path-storage` and the future `ingress` namespace are
intentionally not covered.

## 4. Platform components

| Component | Namespace | Source | Notes |
|---|---|---|---|
| metrics-server v0.9.1 | `kube-system` | [`kubernetes/platform/metrics-server/`](../../kubernetes/platform/metrics-server/) | Vendored upstream manifest + kind patch `--kubelet-insecure-tls` |
| local-path-provisioner | `local-path-storage` | kind default | StorageClass `standard` (default), RWO only, `WaitForFirstConsumer`, `Delete`. Requested size is not enforced |
| CoreDNS, kube-proxy, kindnet | `kube-system` | kind default | |

## 5. Test workloads

| Workload | Namespace | Source | Purpose |
|---|---|---|---|
| `netcheck` (2 replicas + ClusterIP Service) | `apps` | [`kubernetes/tests/network-smoke/`](../../kubernetes/tests/network-smoke/) | Network smoke test: DNS, Service load balancing, endpoints |

## 6. Measured baseline

Measured on 2026-12-10 with the cluster idle; only `netcheck` was deployed.

| Metric | Value |
|---|---|
| Node usage (`kubectl top nodes`) | 190m CPU (1%), 816Mi memory (10%) |
| kind node container (`docker stats`) | 815 MiB of 7.75 GiB |
| Host disk free | ~29 GiB |

## 7. How to verify this baseline

```bash
alias kcs='kubectl --kubeconfig ~/.kube/corestack/config --context kind-corestack-lab'

kcs get nodes                                   # 1 node, Ready
kcs get ns -l app.kubernetes.io/part-of=corestack
kcs get quota,limitrange -A
kcs get apiservice v1beta1.metrics.k8s.io       # AVAILABLE True
kcs top nodes
kcs -n apps get po,svc,endpointslices -o wide   # netcheck: 2 endpoints
kcs -n apps run tmp --rm -it --image=busybox:1.37 -- sh   # then: wget -qO- netcheck

# No drift between Git and the cluster (exit code 0):
kcs diff -f kubernetes/namespaces/namespaces.yaml
kcs diff -k kubernetes/resource-governance
kcs diff -k kubernetes/platform/metrics-server
kcs diff -f kubernetes/tests/network-smoke/netcheck.yaml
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
- **Storage.** local-path volumes live inside the Docker disk image. Requested
  sizes are not enforced, and host disk is limited.
