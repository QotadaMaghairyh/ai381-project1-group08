# Resources and cost considerations — AI381 Group 08

This document separates repository configuration from estimates and unmeasured
costs. No cloud deployment, provider quote, billing record, or measured energy
usage is available. No dollar estimate or free-tier eligibility is assumed.

## Configured Kubernetes resources

Source: [deployment manifest](k8s/deployment.yaml). Totals below include only the
application containers, not Kubernetes, the node OS, Docker, MLflow, or training.

| Application capacity | CPU requests | CPU limits | Memory requests | Memory limits |
| --- | --- | --- | --- | --- |
| One Pod | 100m (0.1 CPU) | 500m (0.5 CPU) | 128Mi | 512Mi |
| Two replicas | 200m (0.2 CPU) | 1000m (1 CPU) | 256Mi | 1024Mi (1Gi) |
| Three Pods during normal rollout | 300m (0.3 CPU) | 1500m (1.5 CPU) | 384Mi | 1536Mi (1.5Gi) |

Requests guide scheduling; limits constrain runtime consumption. These are not
measurements or cloud billing units. CPU throttling can increase inference
latency; exceeding memory limits can kill containers. With `maxUnavailable: 0`
and `maxSurge: 1`, rollout needs spare capacity and can stall without it.
Terminating Pods may briefly increase resource pressure beyond the three-Pod
estimate. Measure model loading and inference before adjusting allocations.

## Local minikube and development

The [runbook](k8s/RUNBOOK.md) proposes a single Docker-driver node with 2 CPUs
and `2048mb` memory as a minimal trial, not a proven reliable allocation. Aws's
actual node resources were not supplied. System components and host workloads
need additional headroom outside the application totals above.

Student 4's machine has 8 GB installed RAM, about 5.8 GB usable by Windows,
and previously reported about 2.7 GiB total in WSL. Available memory was only
about 1.2–1.6 GiB in WSL and 0.62 GiB in Windows. These are shared host resources,
not independent pools to add together. They were insufficient for confidently
starting the proposed node; Aws performed the Kubernetes tests elsewhere.
Reassess Windows, WSL, and Docker resources before startup; never bypass checks
with `--force`.

Local inference and minikube need no rented cloud worker or managed control plane.
That does not make operation cost-free: existing hardware, electricity, disk
space for images/data/artifacts, downloads, and internet service still matter.
Hardware purchase/depreciation and power consumption have not been measured.
GitHub Actions and GHCR usage depend on account terms and quotas, not on whether
the application runs locally.

Training and MLflow consume additional CPU, RAM, and storage not reserved by
these manifests. Concurrent Docker/MLflow workloads reduce local capacity; stop
unrelated services only by agreement and remeasure. Keep optional addons off
unless needed. Stop minikube after testing; delete local state only intentionally.

## Cloud deployment considerations — not provisioned

| Category | Inputs needed for a realistic estimate |
| --- | --- |
| Worker compute | Provider, region, instance shape, node count, runtime hours, OS/Kubernetes overhead, and rollout headroom |
| Managed control plane | Provider/cluster tier, regional pricing, and operating hours; self-managed alternatives still consume compute and maintenance effort |
| Storage | Node disks, container images, datasets, MLflow artifacts/backend, retention, snapshots, and backups |
| Networking | Registry pulls, internet/inter-zone egress, public IPs, and optional NAT or load balancer charges |
| CI and registry | Runner minutes, image build/scan duration, package storage, transfers, repository visibility, and account allowances |
| Observability | Optional monitoring/log ingestion, retention, and collection resources |

The current Service is ClusterIP; it does not provision a cloud load balancer.
Public ingress, managed MLflow hosting, databases, and cloud storage are not
implemented by this repository. Include them only if a future design needs them.
Two Pods on one node are not high availability across node failure; additional
nodes improve resilience but increase compute and potentially network costs.

A future estimate should sum node-hours × node rate, any control-plane fees,
storage × retention, network usage, and CI/registry charges. Obtain dated official
provider rates and real usage assumptions first; apply free allowances only
after checking eligibility. Pod requests alone do not determine the bill.

## Cost controls and remaining measurements

- Keep training/promotion separate from inference when measuring resource needs.
- Measure peak startup/inference memory, CPU, model size, and rollout overhead.
- Record image sizes, CI duration, retained artifact volume, and monthly traffic.
- Retain reproducible model/image versions while reviewing unnecessary storage.
- Use local port forwarding for demonstrations instead of adding public hosting.
- Track active cloud resources and storage separately if cloud testing is added;
  stopping compute may leave billable disks, IPs, or other resources behind.

See [architecture](ARCHITECTURE.md) for component boundaries and the
[runbook](k8s/RUNBOOK.md) for verified results and manual cleanup options.
