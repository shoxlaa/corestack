# CoreStack — Project Status

Last updated: 2026-12-24

This file records what is actually implemented and verified. Plans live in
[CLAUDE.md](../CLAUDE.md) (roadmap) and decisions in [decisions/](decisions/).
The cluster as built is described in
[architecture/cluster-baseline.md](architecture/cluster-baseline.md).

## Current phase

**Phase 1 — Kubernetes Foundation: completed 2026-12-10.**
**Phase 2 — Workloads and Networking: completed 2026-12-14.**
**Phase 3 — Helm and Kustomize: completed 2026-12-24.**

## Completed

| Item | Verified | Notes |
|---|---|---|
| North-south traffic (Gateway API) | 2026-12-14 | NGINX Gateway Fabric 2.9.2 in `ingress`, shared Gateway `main`, HTTPRoute for `demo-api`; `curl` from the Mac returns 200 through NGINX. Decision and measurements: [ADR-0003](decisions/0003-gateway-api-nginx-gateway-fabric.md) |
| Local kind cluster `corestack-lab` | 2026-12-09 | Kubernetes v1.37.0, single control-plane node, Ready, arm64, containerd 2.3.4 |
| System components | 2026-12-09 | CoreDNS, etcd, kube-apiserver, controller-manager, scheduler, kube-proxy, kindnet — all Running, 0 restarts |
| Storage | 2026-12-09 | Default StorageClass `standard` (rancher.io/local-path, `WaitForFirstConsumer`) |
| Kubeconfig model | 2026-12-09 | See [ADR-0001](decisions/0001-dual-kubeconfig-model.md) |
| Project context | 2026-12-09 | `CLAUDE.md` (architecture, roadmap, rules) |
| Git foundation | 2026-12-09 | Repository initialized on `main`, `.gitignore`, MIT `LICENSE`, README, this status file, first ADR |
| GitHub remote | 2026-12-10 | Public repository [github.com/shoxlaa/corestack](https://github.com/shoxlaa/corestack), `origin` over SSH, `main` tracks `origin/main`; commits use the GitHub noreply email |
| Network smoke test | 2026-12-10 | `netcheck` (2 replicas + ClusterIP Service in `apps`) from [kubernetes/tests/network-smoke](../kubernetes/tests/network-smoke/); DNS, Service load balancing and kube-proxy rules verified |
| First incident exercise | 2026-12-10 | Injected Service selector typo → empty endpoints; resolved by re-applying from Git. Report: [incident-reports/2026-12-10-netcheck-empty-endpoints.md](incident-reports/2026-12-10-netcheck-empty-endpoints.md) |
| Second incident exercise | 2026-12-14 | Injected wrong backend port in the `demo-api` HTTPRoute → 500 from NGINX with healthy pods; resolved by re-applying from Git. Report: [incident-reports/2026-12-14-demo-api-route-wrong-port.md](incident-reports/2026-12-14-demo-api-route-wrong-port.md) |
| Helm adoption conflicts (real, not injected) | 2026-12-17 | Server-side apply field-ownership conflicts and a partially applied upgrade while moving `demo-api` to Helm. Report: [incident-reports/2026-12-15-demo-api-helm-adoption-conflicts.md](incident-reports/2026-12-15-demo-api-helm-adoption-conflicts.md) |
| Resource governance | 2026-12-10 | LimitRange `container-defaults` + ResourceQuota `budget` in `system`, `apps`, `monitoring`, `gitops` (later `ingress`) from [kubernetes/resource-governance](../kubernetes/resource-governance/); sizing in [ADR-0002](decisions/0002-namespace-resource-governance.md); defaulting and max-limit rejection tested. Restructured as a Kustomize base on 2026-12-15 (no change in the cluster) |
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

## Phase 1 checklist (completed)

- [x] Create namespaces `system`, `apps`, `monitoring`, `gitops` declaratively.
- [x] Introduce metrics-server to measure real resource usage.
- [x] Introduce ResourceQuota and LimitRange.
- [x] Study Kubernetes networking on the live cluster (kindnet, Services, kube-proxy iptables, CoreDNS).
- [x] Practise incident response (empty endpoints) and write the incident report.
- [x] Document the baseline: [architecture/cluster-baseline.md](architecture/cluster-baseline.md).

## Phase 2 checklist (completed)

Workloads and Networking, 2026-12-10 to 2026-12-14:

- [x] 1. Deployment rollouts and rollback (Deployment → ReplicaSet → Pod, RollingUpdate) on `netcheck`. Observed a zero-downtime rollout to `VERSION=v1` (`maxSurge` 1, `maxUnavailable` 0; never fewer than 2 ready pods).
- [x] 2. Liveness, readiness and startup probes on `netcheck`. A failed readiness probe removed the pod from load balancing (`ready=false`, 1 kube-proxy rule) without a restart, and it recovered on its own. A failed liveness probe restarted the container (`RESTARTS 1`, self-healed). Finding: `httpd` as PID 1 ignores SIGTERM, so every termination waits the full 30 s grace period (exit 137). `demo-api` must handle SIGTERM.
- [x] 3. First application `demo-api`: deployed 2026-12-10 from [apps/demo-api](../apps/demo-api/) and `kubernetes/apps/demo-api/` (replaced by the Helm chart [helm/demo-api](../helm/demo-api/) in Phase 3); 2 replicas, ~38Mi each; ConfigMap via `envFrom`, chaos token in a Secret created out of band (never in Git). Verified: 401 without token; injected `error_rate` 0.5 affects only the pod that received the request (in-memory, per-pod state) → 2/10 failures while both pods stayed Ready (probes do not detect wrong answers); pod deletion took 1.9 s (uvicorn handles SIGTERM) vs 30 s for `netcheck`.
  Original plan: First application `demo-api` (Python/FastAPI with fault injection: latency, 5xx, CPU load) with ConfigMap and Secret. Image loaded into kind with `kind load` (no registry until Phase 4). It will become the demo workload for SentinelML.
- [x] 4. North-south traffic with **Gateway API**: NGINX Gateway Fabric 2.9.2 installed 2026-12-14 from [kubernetes/platform](../kubernetes/platform/) ([ADR-0003](decisions/0003-gateway-api-nginx-gateway-fabric.md)). Verified: hostname routing (200 for `demo-api.localhost`, 404 from NGINX for other hosts), 22/18 split of 40 requests, ~73Mi used in total. Finding: the Gateway reported `Programmed=True` 65 s before its NGINX pod was Ready. Only NGF was measured; the alternatives were compared from their default manifests and documentation.
- [x] 5. Incident exercise on the north-south path ([report](incident-reports/2026-12-14-demo-api-route-wrong-port.md)) and updated [baseline](architecture/cluster-baseline.md).

## Phase 3 checklist (completed)

Helm and Kustomize, started 2026-12-15:

- [x] 1. Resource governance as a Kustomize base: the shared LimitRange lives once in `base/`, each namespace directory adds its quota and PVC limit. Old and new layouts render byte-for-byte identical manifests; `kubectl diff` against the cluster is empty (exit 0).
- [x] 2. Helm chart for `demo-api` in [helm/demo-api](../helm/demo-api/) (not installed yet). `helm lint` passes; the render is identical to the current Kustomize manifests apart from comments; `helm template ... | kubectl diff -f -` against the cluster is empty (exit 0). Only settings that differ between environments are values (replicas, image tag, faults, resources, route hostname); probes and security settings stay fixed in the templates.
- [x] 3. Live `demo-api` moved to the Helm release `demo-api` (2026-12-15/17) without a pod restart (`--take-ownership`). A ConfigMap change rolls the pods through the `checksum/config` annotation: `latencyMs` 0 → 300 measured 4–18 ms → 314–323 ms, rollback back to 6–13 ms. `kubernetes/apps/demo-api/` removed; the chart is the only source. Three field-ownership conflicts (server-side apply after `kubectl apply`) and a partially applied upgrade: [incident report](incident-reports/2026-12-15-demo-api-helm-adoption-conflicts.md).
- [x] 4. Second environment from the same chart (2026-12-22): namespace `apps-dev` with its own quota (300m / 256Mi requests, 512Mi limits, 4 pods, no PVCs) and chaos token, release `demo-api` installed with `-f helm/demo-api/values-dev.yaml` (only the differences: 1 replica, hostname `demo-api-dev.localhost`). Verified: revision 1 deployed, quota usage 50m / 64Mi / 128Mi / 1 pod as calculated, HTTPRoute `Accepted=True`, `GET /chaos` on `demo-api-dev.localhost` answered by the `apps-dev` pod; `apps` pods untouched. Locally an environment is a namespace, not a cluster, to save memory (CLAUDE.md §7).
- [x] 5. Incident exercise (2026-12-22/24): a second release `demo-api-canary` with `errorRate=1` and no route joined the `apps` Service because the chart selected pods only by `app.kubernetes.io/name` → 46/60 → 200. Mitigated by uninstalling the canary. Fixed in chart 0.3.0 (`app.kubernetes.io/instance` in the selector). The naive upgrade, rehearsed on `apps-dev`, failed on the immutable Deployment selector after changing the Service → 0 endpoints, 503. Migrated both environments without downtime (label pods → `delete deploy --cascade=orphan` → `helm upgrade` → delete old ReplicaSets): probe 2274/2274 → 200 at 4 req/s, including a repeat of the canary that no longer receives traffic. Drift check exit 0 for both. [Incident report](incident-reports/2026-12-22-demo-api-shared-selector.md); [ADR-0004](decisions/0004-helm-for-apps-kustomize-for-platform.md): Helm for application releases, Kustomize for platform manifests.

## Next step

Phase 4 — CI/CD: detail the scope first (GitHub Actions, tests, image build and tagging, registry, scanning, a chart render test that catches the shared-selector bug).

## Known issues and risks

| Issue | Impact | Planned action |
|---|---|---|
| kubectl client v1.34 vs server v1.37 (skew > ±1 minor) | Newer API fields may be handled incorrectly | Upgrade kubectl |
| Phases 2, 4 and 12 are thinly specified in the roadmap | Scope unclear when reached | Detail them before starting each phase |
| metrics-server runs with `--kubelet-insecure-tls` (kind kubelets use self-signed serving certs) | Kubelet identity is not verified; traffic is still encrypted | Lab-only trade-off; revisit in Phase 12 (kubelet `serverTLSBootstrap` + approved serving CSRs) |
| Single-node cluster | Scheduling, affinity and node-failure scenarios cannot be demonstrated | Revisit if a scenario requires multiple nodes |
| Access from the Mac depends on `kubectl port-forward` | The tunnel drops when its pod restarts; not usable for load tests | Run k6 inside the cluster |
| Gateway has one NGINX replica and no TLS | Single point of failure; plain HTTP | Phase 12 |
| Docker Desktop does not start automatically after a Mac reboot | The cluster is unreachable (`connection refused`) until it is started | Start Docker Desktop first; the kind node restarts by itself |
| Helm upgrades are not atomic | A failed upgrade can leave some objects changed | Check objects after a failure; ArgoCD sync in Phase 5 |
