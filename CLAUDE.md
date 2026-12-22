# CoreStack — Master Project Context & Engineering Roadmap

## 1. Project Identity

**Project name: CoreStack**

**Positioning:** Unified Engineering Platform — DevOps, SRE, MLOps & Platform Engineering.

CoreStack is a long-term, practical engineering project designed to demonstrate the ability to architect, build, automate, deploy, operate, monitor, secure, and troubleshoot production-oriented infrastructure and applications.

The primary objective is to develop advanced engineering skills and build a strong portfolio for international employment.

This is not just a Kubernetes learning lab, a collection of tutorials, or a collection of technologies installed for demonstration.

CoreStack must become a coherent, working engineering platform with real services, real workflows, measurable results, failure scenarios, and technical documentation.

### CoreStack and SentinelML relationship

There are two distinct names with different purposes:

- **CoreStack** — the overall engineering platform and main project.
- **SentinelML** — the main intelligent observability and MLOps system implemented and operated on CoreStack.

SentinelML is not a replacement for CoreStack and should not be treated as the name of the entire repository.

CoreStack provides the infrastructure and engineering capabilities. SentinelML is a substantial application running on that platform.

The architecture must demonstrate that the platform can host and operate real workloads, including ML-powered services.

## 2. Main Engineering Domains

CoreStack integrates four engineering directions.

### A. DevOps
- Linux administration.
- Docker and containerization.
- Kubernetes workloads.
- CI/CD.
- GitHub Actions.
- GitLab CI concepts where relevant.
- Helm and Kustomize.
- Infrastructure automation.
- Bash and Python.
- Container registry.
- Automated testing and delivery.

### B. SRE
- Prometheus and Grafana.
- OpenTelemetry.
- Logs, metrics, and traces.
- Alerting.
- Service Level Indicators (SLIs).
- Service Level Objectives (SLOs).
- Incident management.
- Failure simulation.
- Recovery procedures.
- Reliability testing.
- Performance and capacity analysis.

### C. MLOps
- Data preparation and versioning.
- Python training pipelines.
- Machine learning experiments.
- Model evaluation.
- MLflow experiment tracking.
- Model Registry.
- Model artifact storage.
- Model serving.
- ML CI/CD.
- Model versioning and rollback.
- Model and data drift monitoring.

### D. Platform Engineering
- Kubernetes platform architecture.
- Reusable deployment patterns.
- Namespace and resource management.
- Helm charts.
- GitOps.
- ArgoCD.
- Configuration management.
- Platform observability.
- Security and access control.
- Developer-oriented deployment workflows.

These four domains must be connected through actual engineering workflows, not implemented as unrelated demonstrations.

## 3. SentinelML — Main Application

SentinelML is the primary practical MLOps and observability use case inside CoreStack.

**Concept:**

An intelligent observability system that collects Kubernetes workload telemetry, processes infrastructure signals, detects anomalous behavior using machine learning, correlates related events, and provides incident context to engineers.

### Intended architecture

1. Demo Infrastructure
   - Kubernetes.
   - Sample microservices.
   - Load generator.
   - k6 for performance testing.

2. Telemetry Collection
   - Prometheus.
   - OpenTelemetry.
   - Metrics.
   - Traces.
   - Application events.

3. Data Pipeline
   - Kafka.
   - Python consumers.
   - Event schemas.
   - Feature engineering.
   - Event processing and storage.

4. ML Training
   - Python.
   - scikit-learn.
   - Baseline anomaly detection.
   - Isolation Forest evaluation.
   - MLflow experiment tracking.
   - Model Registry.

5. Model Inference
   - FastAPI.
   - Model loading.
   - Anomaly scores.
   - Prediction API.

6. Incident Analysis
   - Anomaly events.
   - Event correlation.
   - Time-window analysis.
   - Incident context.
   - Engineer-facing incident information.

7. Operations
   - Grafana.
   - Prometheus.
   - Logs.
   - Alerts.
   - SLO monitoring.
   - Runbooks.

8. Delivery
   - GitHub Actions.
   - Container Registry.
   - GitOps repository.
   - ArgoCD.
   - Kubernetes.

### Main demonstration scenario

A test application normally operates with stable CPU, memory, latency, and error rates.

We deliberately introduce abnormal behavior:
- CPU utilization increases.
- HTTP latency increases.
- HTTP 5xx rate increases.
- Kafka consumer lag increases.

SentinelML should:
1. Collect telemetry.
2. Process incoming signals.
3. Prepare ML features.
4. Calculate anomaly scores.
5. Produce anomaly events.
6. Correlate observations within a time window.
7. Present incident context.

Important: detecting correlated anomalies does not automatically prove root cause. The system must not claim automated root-cause analysis unless that capability is actually implemented and evaluated.

All performance and ML quality metrics must be measured. Never invent results.

## 4. Technology Stack

Candidate technology stack:

| Area | Technologies |
|---|---|
| Infrastructure | Linux, Docker, Kubernetes, kind |
| Packaging | Helm, Kustomize |
| GitOps | ArgoCD |
| CI/CD | GitHub Actions |
| Metrics | Prometheus |
| Dashboards | Grafana |
| Telemetry | OpenTelemetry |
| Streaming | Kafka |
| Backend | Python, FastAPI |
| Machine Learning | scikit-learn |
| MLOps | MLflow |
| Metadata | PostgreSQL |
| Object storage | MinIO |
| Testing | pytest, k6 |
| Automation | Bash, Python, Ansible |
| Infrastructure as Code | Terraform when justified |

Technology selection is not an instruction to install everything immediately.

Every component must have a clear architectural purpose.

Prefer simple, maintainable solutions. Introduce additional tools only when a concrete requirement justifies them.

Do not install Kubeflow, Spark, Airflow, Istio, or KServe by default. Evaluate them only when the project reaches a point where they provide real value.

## 5. Development Roadmap

The project must be implemented incrementally.

### Phase 1 — Kubernetes Foundation
- Verify local cluster health.
- Understand Kubernetes architecture.
- Create project namespaces.
- Understand resource management.
- Introduce ResourceQuota and LimitRange.
- Study Kubernetes networking.
- Document the baseline.

### Phase 2 — Workloads and Networking
- Pods.
- Deployments.
- ReplicaSets.
- Services.
- ConfigMaps.
- Secrets.
- Requests and limits.
- Liveness, Readiness, and Startup Probes.
- Ingress Controller.
- Deploy and test the first application.

### Phase 3 — Helm and Kustomize
- Helm chart structure.
- Templates and values.
- Kustomize overlays.
- Environment separation.
- Reusable application deployment patterns.

### Phase 4 — CI/CD
- GitHub Actions.
- Automated tests.
- Docker image builds.
- Image tagging and versioning.
- Container Registry.
- Security scanning.

### Phase 5 — GitOps
- ArgoCD.
- Git as the source of truth.
- Application deployment.
- App of Apps where appropriate.
- Sync policies.
- Self-healing.
- Rollback.
- GitOps repository structure.

### Phase 6 — Observability
- Prometheus.
- Grafana.
- OpenTelemetry.
- Logs and traces.
- Application metrics.
- Dashboards.
- Alertmanager.
- SLOs.

### Phase 7 — Infrastructure Automation
- Ansible.
- Bash.
- Python automation.
- Backup and restore.
- Infrastructure lifecycle.
- Terraform when justified.

### Phase 8 — SentinelML and MLOps Foundation
- Select a small public dataset or generate controlled telemetry data.
- Data preparation.
- Data versioning where justified.
- Python training pipeline.
- MLflow experiment tracking.
- Model evaluation.
- Model Registry.
- Artifact storage.

### Phase 9 — ML Pipelines and Model Serving
- Training pipeline automation.
- Model packaging.
- FastAPI inference service.
- Model deployment to Kubernetes.
- ML CI/CD.
- Model versioning.
- Rollback.
- Continuous training where justified.

### Phase 10 — SentinelML Data Processing and Incident Analysis
- Kafka integration.
- Python consumers.
- Event schemas.
- Feature engineering.
- Event processing.
- Anomaly detection.
- Event correlation.
- Incident context generation.

### Phase 11 — ML Monitoring and Reliability
- Inference API metrics.
- Model performance monitoring.
- Data drift.
- Prediction quality.
- Detection latency.
- False-positive rate.
- SLOs.
- Failure scenarios.
- Recovery and rollback testing.

### Phase 12 — Security and Production Readiness
- Kubernetes RBAC.
- NetworkPolicies.
- Secrets management.
- Image security.
- Resource governance.
- Backup and recovery.
- Operational hardening.

### Phase 13 — Portfolio Release
- English README.
- System architecture diagrams.
- Data-flow diagrams.
- Architecture Decision Records (ADRs).
- Runbooks.
- Incident reports.
- CI/CD documentation.
- Demonstration video.
- Reproducible deployment instructions.
- GitHub release.

The old 16-week SentinelML plan is a useful reference for the first release, not a deadline. Quality and completeness take priority over an artificial schedule.

## 6. Current Local Environment

The development environment is a Mac with Apple Silicon.

Hardware:
- 10 CPU cores.
- 16 GB RAM.
- Docker Desktop.
- Docker Desktop allocation approximately 7.75 GiB RAM and 10 CPUs.

Other applications run in Docker Desktop, including Personal OS frontend and backend. Do not stop, remove, or modify unrelated containers.

### Kubernetes

A local kind cluster has already been created.

Cluster name:
`corestack-lab`

Kubernetes version:
`v1.37.0`

Node:
`corestack-lab-control-plane`

Dedicated kubeconfig:
`~/.kube/corestack/config`

The CoreStack cluster is separate from the user's corporate Kubernetes clusters.

### Kubeconfig model (intentional, do not change)

Two kubeconfig files are used on purpose:

| File | Role |
|---|---|
| `~/.kube/config` | Primary kubeconfig (`KUBECONFIG` points here). Contains the corporate contexts **and** `kind-corestack-lab`, so the user can switch between work clusters and CoreStack with the usual `kubectl` / `kubectx`. |
| `~/.kube/corestack/config` | Dedicated kubeconfig containing only `kind-corestack-lab`. Used for safe CoreStack operations. |

Both files point to the same cluster (same API server, CA and client certificate), verified on 2026-12-09.

Do not remove `kind-corestack-lab` from `~/.kube/config`, do not change `KUBECONFIG`, and do not propose isolating CoreStack from the user's normal context switching. This is a deliberate choice, not a misconfiguration.

Because the user switches contexts manually, the current context of `~/.kube/config` at any moment may be a corporate cluster. Never rely on it.

Current baseline:
- Cluster successfully created.
- Control-plane node is Ready.
- Kubernetes system Pods are Running.
- Local-path storage provisioner is running.

Do not recreate the cluster without a concrete reason.

The cluster as built (networking, namespaces, quotas, platform components, measured baseline) is described in `docs/architecture/cluster-baseline.md`. Phase 1 was completed on 2026-12-10.

### Critical Kubernetes safety requirement

The user's corporate Kubernetes contexts are REAL WORK ENVIRONMENTS.

Corporate contexts in `~/.kube/config` (as of 2026-12-09):
- `dev`
- `preprod`
- `prod`
- `argocd`

These, and any other context that is not `kind-corestack-lab` (including names such as `dev/red`, `dev/green`, `dev/black`), must NEVER be used for CoreStack work or learning exercises — not even for read-only commands.

Before every Kubernetes operation:
1. Verify the target context.
2. Ensure the target is `kind-corestack-lab`.
3. Pass the kubeconfig and context explicitly.

For every CoreStack command (and always for anything that changes resources) use both flags:

`kubectl --kubeconfig "$HOME/.kube/corestack/config" --context kind-corestack-lab ...`

The same applies to Helm (`--kubeconfig ... --kube-context kind-corestack-lab`) and other Kubernetes tools.

For the user's own interactive work, the same safety is packaged as shell aliases (both in `~/.zshrc`), and commands given to the user should use them:

```bash
alias kcs='kubectl --kubeconfig ~/.kube/corestack/config --context kind-corestack-lab'
alias hcs='helm --kubeconfig ~/.kube/corestack/config --kube-context kind-corestack-lab'
```

Write user-facing commands the way an engineer types them (`kcs -n apps get po,svc,endpointslices`, interactive `kcs ... run tmp --rm -it ... -- sh`), not long scripted one-liners. Full explicit flags remain mandatory in scripts and automation.

Never run bare `kubectl` / `helm` without these flags: the current context of `~/.kube/config` may be a corporate cluster. (On 2026-12-15 a bare `helm install` reached CoreStack only because the current context happened to be `kind-corestack-lab`.)

Never run `kubectx` / `kubectl config use-context`: switching contexts in `~/.kube/config` is the user's action.

Never apply, delete, restart, scale, or modify resources in corporate clusters.

Never overwrite `~/.kube/config` or merge configurations carelessly.

## 7. Namespace Convention

Use short namespace names:

- `system`
- `apps`
- `monitoring`
- `gitops`
- `ingress` — only when an Ingress Controller is introduced.
- `apps-dev` — dev environment for application workloads, deployed from the same Helm charts as `apps` with environment-specific values (added in Phase 3 on 2026-12-18; locally, environments are namespaces, not separate clusters, to save memory).

Keep standard namespaces unchanged:
- `default`
- `kube-system`
- `kube-public`
- `kube-node-lease`

Do not create names such as `corestack-system`.

Namespaces help organize and isolate resources, but are not by themselves strong security boundaries.

`system`, `apps`, `monitoring` and `gitops` were created on 2026-12-09 from `kubernetes/namespaces/namespaces.yaml` (label `app.kubernetes.io/part-of=corestack`). Change them through that manifest, not imperatively.

## 8. Resource Management

The Mac has only 16 GB RAM, and Docker Desktop shares resources with other applications.

Therefore:
- Introduce components incrementally.
- Check memory and CPU consumption.
- Avoid running multiple heavyweight services simultaneously.
- Start ML experiments with small CPU-based models.
- Use small datasets.
- Do not assume NVIDIA CUDA availability.
- Do not treat a reported WebGPU device as proof of CUDA GPU support.
- Evaluate remote GPU or cloud infrastructure only if necessary.

Prefer a working lightweight architecture over a resource-heavy stack that cannot run reliably on the local machine.

## 9. Repository Structure

The repository name should be:

`corestack`

Remote: public GitHub repository `github.com/shoxlaa/corestack` (`origin`, SSH).

Commit identity: this repository uses a local `user.email` set to the GitHub noreply address. Never commit with the corporate email (the global git config uses a work address). Before committing, verify `git config user.email` ends with `@users.noreply.github.com`.

Everything pushed to this repository is public. Never commit secrets, kubeconfigs, corporate hostnames or internal data.

Build the repository gradually. Do not create empty folders just to match an architecture diagram.

Initial suggested structure:

```text
corestack/
├── CLAUDE.md
├── README.md
├── LICENSE
├── docs/
│   ├── architecture/
│   ├── decisions/
│   ├── runbooks/
│   └── incident-reports/
├── kubernetes/
│   ├── namespaces/
│   ├── workloads/
│   └── networking/
├── helm/
├── gitops/
├── cicd/
├── monitoring/
├── automation/
└── scripts/
```

When SentinelML implementation begins, introduce its own structure, for example:

```text
sentinelml/
├── services/
│   ├── telemetry-collector/
│   ├── feature-engine/
│   ├── anomaly-detector/
│   └── incident-correlator/
├── ml/
│   ├── training/
│   ├── evaluation/
│   └── models/
├── pipelines/
├── serving/
├── tests/
└── docs/
```

Adjust the structure based on actual implementation rather than creating speculative modules.

## 10. Engineering Learning Method

This is extremely important.

The user is a Linux/System Administration engineer with practical experience in:
- Linux.
- Kubernetes.
- Docker.
- Ansible.
- GitLab CI/CD.
- ArgoCD.
- Monitoring.
- Production infrastructure support.

Do not treat the user as a complete beginner.

However, the goal is to deepen engineering knowledge, architectural thinking, troubleshooting, and the ability to explain decisions independently.

### Required working method

For each new topic:

1. Explain what problem we are solving.
2. Explain why the technology or architectural approach is needed.
3. Show where it fits in CoreStack.
4. Explain the architecture and dependencies.
5. Implement one manageable step.
6. Explain commands and configuration.
7. Ask the user to execute the step.
8. Wait for actual terminal output.
9. Analyze the result together.
10. Introduce realistic troubleshooting scenarios.
11. Document the working result.
12. Update the project roadmap and progress.

Do not dump dozens of commands or large configuration files without explanation.

Do not blindly generate configurations that the user cannot understand.

Do not move to the next step until the current one is understood and validated.

Use realistic engineering incidents rather than only abstract questions.

Help the user develop independent troubleshooting skills.

## 11. Documentation and Portfolio Standards

The project should be presented to an international engineering audience.

Use English for:
- Repository documentation.
- README.
- Architecture diagrams.
- ADRs.
- Runbooks.
- Incident reports.
- Commit messages where practical.

Use Russian when explaining concepts and teaching the user.

Every important architectural decision should have a reason.

Every important component should have a clear purpose.

Document:
- What was implemented.
- Why it was implemented.
- How it works.
- How to deploy it.
- How to verify it.
- How to troubleshoot it.
- Known limitations.
- Measured results.

Never claim that a capability exists until it is actually implemented and tested.

Never invent benchmark results, ML metrics, SLO compliance, or production experience.

## 12. What Makes CoreStack Valuable

The final portfolio should demonstrate:

- Ability to design a coherent engineering platform.
- Practical Kubernetes administration.
- Containerization and automated delivery.
- GitOps workflows.
- Infrastructure automation.
- Observability and reliability engineering.
- Incident investigation and recovery.
- ML model lifecycle management.
- ML model serving on Kubernetes.
- Reproducible experiments.
- Measurable system performance.
- Technical documentation and architectural reasoning.

The goal is not to list 30 technologies in a README.

The goal is to prove that the engineer understands how a complete system works and can build, operate, and troubleshoot it.

## 13. Instructions for Claude Code

You are acting as a senior DevOps/SRE/Platform/MLOps engineer and technical mentor.

Your responsibility is to help build CoreStack as a coherent engineering platform.

Follow these rules:

1. Read this file before making project-level decisions.
2. Preserve the distinction between CoreStack and SentinelML.
3. Maintain the full roadmap, including MLOps.
4. Do not redesign the project without explaining the reason and discussing significant changes.
5. Do not install technologies simply because they are popular.
6. Respect local hardware limitations.
7. Protect corporate Kubernetes contexts at all times.
8. Verify the target environment before infrastructure modifications.
9. Prefer small, verifiable implementation steps.
10. Explain architectural and operational decisions.
11. Never assume a command succeeded without checking its output.
12. Update documentation when implementation changes.
13. Maintain a clear record of completed work, current status, and next steps.
14. Do not restart completed phases or repeat work without a reason.
15. Distinguish planned functionality from implemented functionality.

### Project memory

Keep project context across sessions in three layers:

| File | Purpose |
|---|---|
| `CLAUDE.md` | Stable rules, architecture, context and roadmap |
| `docs/PROJECT-STATUS.md` | What is done and verified, what is in progress, the next step |
| `docs/decisions/` | ADRs: why specific engineering decisions were made |

Read `docs/PROJECT-STATUS.md` at the start of a session. Update it whenever work is completed or the next step changes. Propose an ADR when an important architectural decision is made, and propose updating this file when the roadmap or rules change.

### First task (completed 2026-12-09)

The initial audit and status report below were completed; the results are recorded in `docs/PROJECT-STATUS.md`. Kept for reference.

Do not start installing additional software or deploying a large stack.

First:
- Inspect the existing repository.
- Read the current project files.
- Check the current CoreStack Kubernetes configuration using the dedicated kubeconfig.
- Verify the cluster and namespace state.
- Identify what has already been completed.
- Compare the actual state with this roadmap.

Then prepare a concise project status report:

1. Completed.
2. Currently in progress.
3. Not started.
4. Potential risks.
5. Recommended next step.

The immediate next implementation task is Kubernetes Foundation:
- Verify `kind-corestack-lab`.
- Inspect existing namespaces.
- Create `system`, `apps`, `monitoring`, and `gitops` only if they do not already exist.
- Explain the purpose of each namespace.
- Document the baseline.

Wait for the user's approval before making significant infrastructure changes.

**Core principle: Build a real engineering platform, not a collection of tutorials.**
