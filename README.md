# CoreStack

**CoreStack** is a local engineering platform and portfolio project
focused on DevOps, SRE, Platform Engineering, and MLOps.

## Vision

Build a reproducible, observable, secure, and automated infrastructure
platform that demonstrates real-world engineering practices.

## Engineering Domains

- DevOps and Infrastructure Automation
- Site Reliability Engineering (SRE)
- Machine Learning Operations (MLOps)
- Platform Engineering

## Architecture

CoreStack is the parent engineering platform.

SentinelML is the main application running on CoreStack: an intelligent
observability and MLOps system that detects anomalous workload behavior
and provides incident context to engineers.

## Environment

- Local development environment
- Kubernetes: kind
- Cluster: corestack-lab
- Architecture: ARM64

## Repository Structure

Documentation and infrastructure directories will evolve
alongside actual implementation.

## Project Status

Phase 1 (Kubernetes foundation) and Phase 2 (workloads and networking) are complete.
In progress: Phase 3 (Helm and Kustomize).
See [docs/PROJECT-STATUS.md](docs/PROJECT-STATUS.md) for verified progress
and [docs/decisions/](docs/decisions/) for architecture decision records.

## Engineering Principles

- Infrastructure as Code
- GitOps
- Reproducibility
- Security by design
- Observable systems
- Automation
- Documented architectural decisions

## License

[MIT](LICENSE)

