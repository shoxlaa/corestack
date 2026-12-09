# ADR-0001: Dual kubeconfig model for the CoreStack cluster

- Status: Accepted
- Date: 2026-12-09

## Context

CoreStack runs on a local kind cluster, `corestack-lab`, on the same workstation
that is used to operate real corporate Kubernetes clusters (`dev`, `preprod`,
`prod`, `argocd`).

The engineer switches between clusters daily with `kubectl` and `kubectx`, using
`~/.kube/config` as the primary kubeconfig (`KUBECONFIG` points to it).

Two goals conflict:

1. CoreStack must be reachable through normal context switching.
2. Learning exercises and experiments must never reach a corporate cluster by
   accident, for example because the current context was left on `prod`.

## Decision

Keep two kubeconfig files that point to the same cluster:

| File | Contents | Purpose |
|---|---|---|
| `~/.kube/config` | Corporate contexts and `kind-corestack-lab` | Day-to-day context switching with `kubectl` / `kubectx` |
| `~/.kube/corestack/config` | Only `kind-corestack-lab` | Safe CoreStack operations |

Every CoreStack command passes both the kubeconfig and the context explicitly:

```bash
kubectl --kubeconfig "$HOME/.kube/corestack/config" --context kind-corestack-lab ...
helm    --kubeconfig "$HOME/.kube/corestack/config" --kube-context kind-corestack-lab ...
```

Automation (scripts, Claude Code) never relies on the current context and never
switches contexts in `~/.kube/config`.

## Alternatives considered

- **Point `KUBECONFIG` only at the dedicated file** (for example via direnv).
  Safest, but removes CoreStack from normal `kubectx` switching. Rejected.
- **Single kubeconfig, rely on the current context.** Convenient, but one
  forgotten context switch sends a mutation to a work cluster. Rejected.

## Consequences

- Commands are longer; wrappers or aliases may be added later for brevity.
- The dedicated file contains a single context, so it cannot target a corporate
  cluster even if `--context` is omitted.
- If the kind cluster is recreated, both files must be refreshed. Verify that the
  server address and certificates match in both files.

## Verification (2026-12-09)

- `kind-corestack-lab` is present in both files.
- API server address, CA and client certificate fingerprints match.
- `kubectl --kubeconfig ~/.kube/config --context kind-corestack-lab get nodes`
  returns the Ready node.
