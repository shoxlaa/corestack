# ADR-0002: Resource governance for project namespaces

- Status: Accepted (applied 2026-12-10)
- Date: 2026-12-10

## Context

CoreStack runs on a single kind node inside Docker Desktop on a 16 GB Mac.
The Docker VM has 10 CPUs and 7.75 GiB of memory, shared with unrelated
containers (Personal OS frontend and backend).

The roadmap adds heavy components over time:
- ArgoCD in `gitops`;
- Prometheus and Grafana in `monitoring`;
- Kafka, PostgreSQL, MinIO and MLflow in `system`;
- demo services and SentinelML in `apps`.

Without limits, one misconfigured component can exhaust the VM. Examples are
Prometheus with unbounded retention or a memory leak in a demo service. The
whole cluster, and the unrelated containers next to it, would degrade.

The kind node reports the whole Docker VM as allocatable. Because of that,
`kubectl top` percentages overstate the headroom actually available to CoreStack.

Measured on 2026-12-09/10 (idle cluster, system components only):

- node usage: ~170–210m CPU, ~770 MiB memory;
- `kube-system` requests: 1050m CPU, 490 MiB memory;
- Personal OS containers: ~100 MiB;
- host disk free: ~29 GiB. local-path volumes live inside the Docker disk image.

## Decision

Every project namespace gets a `LimitRange` and a `ResourceQuota`:
- `LimitRange/container-defaults` sets defaults and per-object maximums.
- `ResourceQuota/budget` sets the per-namespace budget.

### Memory budget

| Item | Memory |
|---|---|
| Docker VM total | 7.75 GiB |
| VM OS and Docker overhead (assumption, not measured) | ~0.75 GiB |
| Personal OS containers + headroom | ~0.5 GiB |
| kind control plane and `kube-system` (measured usage) | ~0.8 GiB |
| **Left for project workloads** | **~5.7 GiB** |

### Namespace budgets

| Namespace | requests.cpu | requests.memory | limits.memory | pods | PVCs | requests.storage |
|---|---|---|---|---|---|---|
| `system` | 1500m | 1536Mi | 2Gi | 15 | 5 | 6Gi |
| `apps` | 1500m | 1Gi | 1536Mi | 20 | 3 | 2Gi |
| `monitoring` | 1 | 1536Mi | 2Gi | 15 | 3 | 5Gi |
| `gitops` | 500m | 768Mi | 1Gi | 10 | 1 | 1Gi |
| **Total** | **4.5** | **4.75 GiB** | **6.5 GiB** | | | **14 GiB** |

The budgets follow these rules:

- **Memory requests: ~4.75 GiB in total**, about 80% of the ~5.7 GiB left for
  project workloads. If everything requested is scheduled, the node still has
  headroom.
- **Memory limits: 6.5 GiB in total.** This is a modest overcommit. It is
  acceptable because heavyweight components are not meant to run at peak
  simultaneously (CLAUDE.md §8). If it happens anyway, the first symptom is
  OOMKilled containers, not a frozen Mac.
- **Storage: 14 GiB in total**, about half of the free host disk.

### Container defaults (all four namespaces)

- `defaultRequest`: 50m CPU, 64Mi memory.
- `default` limit: 256Mi memory.
- `max`: 1Gi memory per container.
- The maximum PVC size is set per namespace and is never larger than that
  namespace's storage quota.

### No CPU limits

CPU quotas and defaults cover **requests only**. There are no CPU limits by
default:

- CPU is compressible. Fair sharing under contention comes from requests (CFS
  shares).
- CPU limits cause throttling even when the node is idle, which distorts the
  latency signals that SentinelML will analyse.
- Memory is not compressible, so memory has both requests and limits.

## Consequences

- Once a quota covers `requests.cpu`, `requests.memory` or `limits.memory`,
  every pod in that namespace must declare them. LimitRange defaults fill them
  in, so manifests without `resources` still work, but they get small defaults.
  Real workloads must set explicit, measured values.
- Defaults are a safety net, not a sizing strategy. With the default 256Mi
  memory limit, `apps` fits only 6 default-sized pods (1536Mi / 256Mi), well
  before `pods: 20`. Real workloads must set explicit, smaller values.
- A container asking for more than 1Gi of memory is rejected at admission. If a
  real component needs more (for example Kafka or Prometheus), raise the limit
  deliberately in Git and record why.
- Pods that exceed the namespace budget fail at creation with `exceeded quota`.
  The Deployment shows the error in its ReplicaSet events, not on a pod.
- Without CPU limits, a runaway process can use all 10 VM CPUs and slow down the
  Mac. This is accepted. Docker Desktop's CPU allocation is the outer bound. The
  CPU-spike demo scenario may set an explicit CPU limit on its own workload.
- The budgets are initial estimates. Revise them when real components arrive,
  based on `kubectl top` and `kubectl describe resourcequota`.
- `kube-system` and `local-path-storage` are not covered. `ingress` was added later
  with its own budget, see [ADR-0003](0003-gateway-api-nginx-gateway-fabric.md).

## Verification (2026-12-10)

- `kubectl diff -k kubernetes/resource-governance` shows no drift.
- A pod without `resources` in `apps` was admitted. LimitRanger set requests
  50m CPU / 64Mi and limit 256Mi, and the pod got QoS class `Burstable`. Quota
  usage became: `pods` 1, `requests.cpu` 50m, `requests.memory` 64Mi,
  `limits.memory` 256Mi.
- A container with `limits.memory: 2Gi` was rejected with `Forbidden: maximum
  memory usage per Container is 1Gi, but limit is 2Gi`. LimitRanger runs before
  the ResourceQuota check.

## Alternatives considered

- **No governance until workloads exist.** Rejected. Retrofitting quotas onto
  running workloads causes surprise admission failures.
- **CPU limits everywhere.** Rejected because of throttling, see the decision
  above.
- **One LimitRange and quota template applied through Kustomize.** Deferred to
  Phase 3 (Helm and Kustomize). Four explicit files are easier to read and review
  now.

## Update 2026-12-15: Kustomize base

The repeated files were replaced with a Kustomize base in Phase 3:

- `base/limitrange.yaml` holds the container defaults once. It has no namespace.
- Each namespace directory includes the base, sets `namespace:`, adds its own
  `quota.yaml` and patches in its PVC size limit (`ingress` has none).
- ResourceQuota is **not** templated. Every budget is different, so five small
  explicit files are easier to review than one template with substitutions.

Verification: the old and new layouts render byte-for-byte identical manifests
(`kubectl kustomize`), and `kubectl diff -k kubernetes/resource-governance`
against the live cluster is empty (exit 0). The budgets above are unchanged.

## Update 2026-12-18: `apps-dev`

A dev environment for application workloads was added in Phase 3 (second
environment from the same Helm chart). Budget:

| Namespace | requests.cpu | requests.memory | limits.memory | pods | PVCs |
|---|---|---|---|---|---|
| `apps-dev` | 300m | 256Mi | 512Mi | 4 | 0 |

- Sized for one demo-api pod plus one surge pod during a rolling update, and
  one default-sized debug pod.
- Project memory requests now total ~5.4 GiB (4.75 GiB above, 384Mi `ingress`,
  256Mi `apps-dev`) of the ~5.7 GiB left for project workloads. The headroom
  is small: the next heavyweight component needs budgets revised from measured
  usage, not added on top.

