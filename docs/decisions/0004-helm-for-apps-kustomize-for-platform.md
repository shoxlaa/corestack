# ADR-0004: Helm for application releases, Kustomize for platform manifests

- Status: Accepted
- Date: 2026-12-24

## Context

In Phase 3 CoreStack started using both tools:

- `kubernetes/resource-governance/` became a Kustomize base with one overlay per
  namespace (commit `bef7955`).
- `demo-api` moved from `kubectl apply -k` to the Helm chart `helm/demo-api`
  (commit `9398af9`), and got a second environment, `apps-dev`, from the same
  chart (commit `0a8c6fe`).
- Platform components (Gateway API CRDs, NGINX Gateway Fabric, metrics-server)
  were already vendored upstream manifests with Kustomize patches.

Without a rule, every new component would start a new discussion, and the same
kind of object could end up managed in two ways. Two owners for one object have
already caused an incident
([2026-12-15](../incident-reports/2026-12-15-demo-api-helm-adoption-conflicts.md)).

## Decision

| Use | For | Examples in CoreStack |
|---|---|---|
| **Helm** | Workloads we build and release: one chart, deployed many times with different values, with release history and rollback | `helm/demo-api` → `apps`, `apps-dev` |
| **Kustomize** | Platform and governance manifests: the same objects in every namespace with small differences, and upstream manifests we vendor unchanged and patch | `kubernetes/resource-governance`, `kubernetes/platform/*` |
| **Plain manifests** | Single objects with no variation | `kubernetes/namespaces/namespaces.yaml`, `kubernetes/platform/gateway/gateway.yaml` |

Rules:

1. **One owner per object.** An object is managed by Helm or by
   `kubectl apply`, never both. When an object moves to Helm, its manifest is
   removed from `kubernetes/`.
2. **Environments of an application are values files**: `values.yaml` plus
   `values-<env>.yaml` with only the differences. Environments of governance
   are Kustomize overlays.
3. **Third-party software** is installed from vendored upstream manifests plus
   Kustomize patches, with the source URL, version and sha256 in the
   kustomization comment. A third-party Helm chart is acceptable when upstream
   ships only a chart or the values interface is clearly simpler. Decide it per
   component and record the reason.
4. **Charts of our own applications** must make selectors unique per release
   (`app.kubernetes.io/instance`) from the first version
   ([incident 2026-12-22](../incident-reports/2026-12-22-demo-api-shared-selector.md)).

## Why

| Need | Helm | Kustomize |
|---|---|---|
| Release history, `rollback <revision>` | Yes | No (Git history only) |
| Parameters (`replicaCount`, hostname, faults) | Values with a schema the chart defines | Patches; every new parameter is a new patch |
| Vendored upstream manifest, unchanged | Needs a chart around it | `resources:` plus patches, upstream file untouched, easy to diff on upgrade |
| Same object in many namespaces | Possible, but one release per namespace | Base plus small overlays, all applied with one `apply -k` |
| Built into `kubectl` | No | Yes (`kubectl apply -k`) |

Applications change often and need a quick way back to a known revision.
Platform manifests change rarely, mostly on an upstream upgrade, and the
important review question there is "what differs from upstream", which a patch
answers directly.

## Consequences

- Two tools to know. Each one has a clear area, so this is a small cost.
- Kustomize objects have no release history. Rollback means reverting the commit
  and applying again. ArgoCD in Phase 5 will apply both kinds from Git.
- Helm applies a release object by object, not atomically. After a failed
  upgrade, check the objects, not only the release status (both incidents
  above).

## Alternatives considered

| Option | Why not |
|---|---|
| Helm for everything, including governance | One release per namespace just to create a LimitRange and a ResourceQuota; templates for objects that have no parameters |
| Kustomize for everything, including `demo-api` | No release history or `rollback`. This is how `demo-api` started; it moved to Helm in Phase 3 for that reason |
| Helm with a Kustomize post-renderer | Two tools on one object. Not needed while the charts are our own |

## Revisit when

- A third-party component ships only as a Helm chart (likely: kube-prometheus-stack,
  ArgoCD, Kafka operator). Apply rule 3 and record the choice.
- ArgoCD is introduced (Phase 5). It renders both Helm and Kustomize, so this
  rule should not change, only who runs the apply.
