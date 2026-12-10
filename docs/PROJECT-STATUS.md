# CoreStack — Project Status

Last updated: 2026-12-09

This file records what is actually implemented and verified. Plans live in
[CLAUDE.md](../CLAUDE.md) (roadmap) and decisions in [decisions/](decisions/).

## Current phase

**Phase 1 — Kubernetes Foundation** (in progress).

## Completed

| Item | Verified | Notes |
|---|---|---|
| Local kind cluster `corestack-lab` | 2026-12-09 | Kubernetes v1.37.0, single control-plane node, Ready, arm64, containerd 2.3.4 |
| System components | 2026-12-09 | CoreDNS, etcd, kube-apiserver, controller-manager, scheduler, kube-proxy, kindnet — all Running, 0 restarts |
| Storage | 2026-12-09 | Default StorageClass `standard` (rancher.io/local-path, `WaitForFirstConsumer`) |
| Kubeconfig model | 2026-12-09 | See [ADR-0001](decisions/0001-dual-kubeconfig-model.md) |
| Project context | 2026-12-09 | `CLAUDE.md` (architecture, roadmap, rules) |
| Git foundation | 2026-12-09 | Repository initialized on `main`, `.gitignore`, MIT `LICENSE`, README, this status file, first ADR |
| GitHub remote | 2026-12-10 | Public repository [github.com/shoxlaa/corestack](https://github.com/shoxlaa/corestack), `origin` over SSH, `main` tracks `origin/main`; commits use the GitHub noreply email |
| Resource governance | 2026-12-10 | LimitRange `container-defaults` + ResourceQuota `budget` in `system`, `apps`, `monitoring`, `gitops` from [kubernetes/resource-governance](../kubernetes/resource-governance/); sizing in [ADR-0002](decisions/0002-namespace-resource-governance.md); defaulting and max-limit rejection tested |
| metrics-server v0.9.1 | 2026-12-09 | `kube-system`, from [kubernetes/platform/metrics-server](../kubernetes/platform/metrics-server/) (vendored upstream manifest + kind patch `--kubelet-insecure-tls`); APIService `v1beta1.metrics.k8s.io` Available; `kubectl top` works |
| Project namespaces | 2026-12-09 | `system`, `apps`, `monitoring`, `gitops` from [kubernetes/namespaces/namespaces.yaml](../kubernetes/namespaces/namespaces.yaml); all `Active`, labelled `app.kubernetes.io/part-of=corestack`; `kubectl diff` shows no drift |

## Baseline (measured 2026-12-09)

- Cluster container memory: ~717 MiB of 7.75 GiB Docker Desktop allocation.
- Node requests: 950m CPU, 290Mi memory (system components only).
- Namespaces before Phase 1: `default`, `kube-system`, `kube-public`, `kube-node-lease`, `local-path-storage` (kind default).
- Before Phase 1: no ResourceQuota, LimitRange, NetworkPolicy, Ingress, CRDs or PVCs.

Measured with metrics-server (2026-12-09, idle cluster, system components only):

| Metric | Value |
|---|---|
| Node usage (`kubectl top nodes`) | 197m CPU (1%), 761Mi memory (9%) |
| Node requests / limits | 1050m CPU / none; 490Mi / 340Mi memory |
| Largest consumer | kube-apiserver: 52m CPU, 233Mi |
| metrics-server itself | 4m CPU, 17Mi (requests 100m / 200Mi) |
| kind node container (`docker stats`) | 762 MiB of 7.75 GiB |

Note: the metrics-server APIService reported `False (FailedDiscoveryCheck)` for ~27 s after the pod started, until the first scrape completed. This is expected start-up behaviour, not a failure.

## In progress

Phase 1 — Kubernetes Foundation:

- [x] Create namespaces `system`, `apps`, `monitoring`, `gitops` declaratively.
- [x] Introduce metrics-server to measure real resource usage.
- [x] Introduce ResourceQuota and LimitRange.
- [ ] Study Kubernetes networking (kindnet, Services, CoreDNS) and document it.
- [ ] Document the baseline (architecture overview of the cluster as built).

## Next step

Finish Phase 1: walk through cluster networking on the live cluster (pod CIDR, Services, kube-proxy, CoreDNS) and write a short baseline architecture document. Then Phase 2 (workloads and networking).

## Known issues and risks

| Issue | Impact | Planned action |
|---|---|---|
| kubectl client v1.34 vs server v1.37 (skew > ±1 minor) | Newer API fields may be handled incorrectly | Upgrade kubectl |
| Phases 2, 4 and 12 are thinly specified in the roadmap | Scope unclear when reached | Detail them before starting each phase |
| metrics-server runs with `--kubelet-insecure-tls` (kind kubelets use self-signed serving certs) | Kubelet identity is not verified; traffic is still encrypted | Lab-only trade-off; revisit in Phase 12 (kubelet `serverTLSBootstrap` + approved serving CSRs) |
| Single-node cluster | Scheduling, affinity and node-failure scenarios cannot be demonstrated | Revisit if a scenario requires multiple nodes |
