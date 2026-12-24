# demo-api Helm chart

Deploys `demo-api` (source: [apps/demo-api](../../apps/demo-api/)): a Deployment,
a ConfigMap, a ClusterIP Service and an HTTPRoute on the shared Gateway.
Since 2026-12-15 this chart is the only deployed source of `demo-api`.

## Prerequisites (CoreStack cluster only)

1. Image loaded into kind (no registry until Phase 4):
   `kind load docker-image demo-api:0.1.0 --name corestack-lab`
2. Chaos token Secret, created out of band and **never stored in Git**:
   `kcs -n apps create secret generic demo-api-chaos --from-literal=token="$(openssl rand -hex 16)"`
   (one per namespace, with a different token in each environment)
3. Gateway `main` exists: `kcs apply -f kubernetes/platform/gateway/gateway.yaml`

`kcs` and `hcs` are the CoreStack aliases from `CLAUDE.md` (explicit kubeconfig
and context).

## Operate

```bash
hcs -n apps upgrade --install demo-api helm/demo-api   # install or upgrade
hcs -n apps history demo-api                            # revisions
hcs -n apps rollback demo-api <revision>                # always name the revision
helm template demo-api helm/demo-api -n apps | kcs diff -f -   # drift check, exit 0
```

## Environments

| Environment | Namespace | Values | Hostname |
|---|---|---|---|
| main | `apps` | `values.yaml` | `demo-api.localhost` |
| dev | `apps-dev` | `values.yaml` + [`values-dev.yaml`](values-dev.yaml) | `demo-api-dev.localhost` |

`values-dev.yaml` holds only the differences. Files given with `-f` are merged
left to right on top of `values.yaml`; `--set` overrides all files.

```bash
hcs -n apps-dev upgrade --install demo-api helm/demo-api -f helm/demo-api/values-dev.yaml
helm template demo-api helm/demo-api -n apps-dev -f helm/demo-api/values-dev.yaml | kcs diff -f -
```

The namespace must carry `app.kubernetes.io/part-of=corestack`, otherwise the
shared Gateway rejects the route.

## Values

Only settings that differ between environments are values: replicas, image
tag, fault injection, resources and the route hostname. Probes and security
settings are fixed in the templates.

Changing any ConfigMap value changes the `checksum/config` annotation in the
pod template, so the pods roll automatically.

## Selector labels

The Deployment and the Service select pods by `app.kubernetes.io/name` **and**
`app.kubernetes.io/instance` (the release name), since chart 0.3.0. Without
`instance`, a second release of this chart in the same namespace joins the
first release's Service
([incident 2026-12-22](../../docs/incident-reports/2026-12-22-demo-api-shared-selector.md)).

A Deployment selector is immutable. A plain `helm upgrade` that changes the
selector labels fails on the Deployment **after** the Service was updated,
which leaves the Service with 0 endpoints (NGINX answers 503). To change them
without downtime:

1. Label the running pods with the new labels:
   `kcs -n <ns> label po -l app.kubernetes.io/name=demo-api app.kubernetes.io/instance=demo-api`
2. Delete only the Deployment, keep its ReplicaSets and pods:
   `kcs -n <ns> delete deploy demo-api --cascade=orphan`
3. Upgrade: `hcs -n <ns> upgrade demo-api helm/demo-api [-f values-<env>.yaml]`
4. When the new pods are Ready, delete the old ReplicaSets, including history
   ReplicaSets with 0 replicas: `kcs -n <ns> get rs` and `kcs -n <ns> delete rs <name> ...`

Keep the time between steps 2 and 3 short: no Deployment means no pod is
recreated if one dies.

## Notes

- `rollback` without a revision goes to the revision before the current one.
  Repeating it undoes the previous rollback.
- A failed upgrade can be partially applied: check the objects, not only the
  release status.
- Field ownership history when moving from `kubectl apply` to Helm:
  [incident report 2026-12-15](../../docs/incident-reports/2026-12-15-demo-api-helm-adoption-conflicts.md).
