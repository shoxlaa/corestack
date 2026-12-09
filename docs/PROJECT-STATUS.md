# CoreStack — Project Status

Last updated: 2026-12-09

This file records what is actually implemented and verified. Plans live in
[CLAUDE.md](../CLAUDE.md) (roadmap) and decisions in [decisions/](decisions/).

## Current phase

**Phase 1 — Kubernetes Foundation** (not started; prerequisites in place).

## Completed

| Item | Verified | Notes |
|---|---|---|
| Local kind cluster `corestack-lab` | 2026-12-09 | Kubernetes v1.37.0, single control-plane node, Ready, arm64, containerd 2.3.4 |
| System components | 2026-12-09 | CoreDNS, etcd, kube-apiserver, controller-manager, scheduler, kube-proxy, kindnet — all Running, 0 restarts |
| Storage | 2026-12-09 | Default StorageClass `standard` (rancher.io/local-path, `WaitForFirstConsumer`) |
| Kubeconfig model | 2026-12-09 | See [ADR-0001](decisions/0001-dual-kubeconfig-model.md) |
| Project context | 2026-12-09 | `CLAUDE.md` (architecture, roadmap, rules) |
| Git foundation | 2026-12-09 | Repository initialized on `main`, `.gitignore`, MIT `LICENSE`, README, this status file, first ADR |

## Baseline (measured 2026-12-09)

- Cluster container memory: ~717 MiB of 7.75 GiB Docker Desktop allocation.
- Node requests: 950m CPU, 290Mi memory (system components only).
- Namespaces: `default`, `kube-system`, `kube-public`, `kube-node-lease`, `local-path-storage` (kind default).
- No ResourceQuota, LimitRange, NetworkPolicy, Ingress, CRDs or PVCs.
- metrics-server is not installed (`kubectl top` unavailable).

## In progress

Nothing.

## Next step

Phase 1 — Kubernetes Foundation:

1. Create namespaces `system`, `apps`, `monitoring`, `gitops` declaratively (`kubernetes/namespaces/`).
2. Introduce metrics-server to measure real resource usage.
3. Introduce ResourceQuota and LimitRange.
4. Document the baseline.

## Known issues and risks

| Issue | Impact | Planned action |
|---|---|---|
| kubectl client v1.34 vs server v1.37 (skew > ±1 minor) | Newer API fields may be handled incorrectly | Upgrade kubectl |
| No Git remote | Phase 4 (GitHub Actions) requires GitHub | Create GitHub repository before Phase 4 |
| Phases 2, 4 and 12 are thinly specified in the roadmap | Scope unclear when reached | Detail them before starting each phase |
| Single-node cluster | Scheduling, affinity and node-failure scenarios cannot be demonstrated | Revisit if a scenario requires multiple nodes |
