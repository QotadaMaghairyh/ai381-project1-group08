# Architecture — AI381 Group 08

The diagram describes the implemented components and their intended connections.
It does not imply that every step has been executed successfully. Training and
promotion are manual; CI packages artifacts already present in the checkout.

```mermaid
flowchart TD
    Data["CSV data and schema validation"] --> Training["Manual training: src/train/train_mlflow.py"]
    Training --> Tracking["MLflow: runs, metrics, lineage, model artifacts"]
    Tracking --> Gate["Manual promotion: scripts/promote.py"]
    Baseline["artifacts/champion.json: current baseline"] --> Gate
    Gate -->|"accept: latency and F1 thresholds"| Registry["MLflow registry: churn-model champion alias"]
    Registry --> Export["Export model.joblib, metadata.json, champion.json"]
    Export -->|"manual review and Git integration"| Repo["Repository source and committed artifacts"]
    API["FastAPI source: health, predict, metrics"] --> Repo
    Repo -->|"PR to main or push to main"| Actions["GitHub Actions"]
    Actions --> Tests["ruff and pytest"]
    Tests --> Build["Multi-stage Docker build: FastAPI plus artifacts"]
    Build --> Image["Docker image: UID 10001, port 8000"]
    Image --> Scan["Trivy: vulnerability findings are nonblocking"]
    Scan -->|"push to main only"| GHCR["GHCR: commit-based image tags"]
    GHCR -->|"manual image selection and manifest application"| Deployment["Minikube Deployment: ml-inference, 2 replicas"]
    Deployment --> Pods["FastAPI Pods: packaged champion model"]
    Client["Local test client"] -->|"manual port-forward to Service"| Service["ClusterIP ml-inference: 8000 to http"]
    Service --> Pods
```

## Training and serving

- `src/train/train_mlflow.py` trains logistic regression, random forest, and
  gradient boosting candidates. MLflow records parameters, AUC/F1, slice metrics,
  p95 latency, model size, data hash, and model signature.
- `scripts/promote.py` filters candidates to p95 latency at most 25 ms and
  requires F1 improvement of at least 0.005 over an existing champion. With no
  champion, the first eligible best candidate can be promoted. Rejection exits 1.
- Successful promotion updates the MLflow registry and exports model/metadata
  files into `artifacts/`. Packaging uses these files; serving reads them at
  startup and does not query MLflow for every prediction.
- `src/train/train.py` is a separate basic training path with AUC gate 0.70,
  default output `models/`, and use by test fixtures. It is not the MLflow
  promotion path; the API's default artifact directory is `artifacts/`.

## Packaging and automation boundaries

The Dockerfile installs pinned requirements, copies source and artifacts, defines
`appuser` with UID 10001, and starts Uvicorn on `0.0.0.0:8000`. The image's Docker
health check is separate from Kubernetes' startup/readiness/liveness probes.

`.github/workflows/ci.yml` runs lint/tests before image build and Trivy scanning.
The scanner uses `--exit-code 0` and ignores unfixed vulnerabilities; findings do
not gate publishing. Registry login and publishing run only for pushes to main.
There is no automated MLflow training/promotion or Kubernetes deployment job.
Exported artifacts and deployment image references require manual integration.

## Kubernetes runtime

`k8s/deployment.yaml` defines two replicas, Pod UID 10001, non-root enforcement,
disabled privilege escalation, dropped capabilities, resource requests/limits,
and three `/health` probes. `k8s/service.yaml` selects `app: ml-inference` and
routes port 8000 to named container port `http` (8000). ClusterIP provides internal
access; port forwarding is a manual local testing connection, not public hosting
or proof of Service load balancing.

The Deployment replaces deleted Pods. Rolling updates normally allow one extra
Pod while keeping existing replicas available; terminating Pods can temporarily
increase resource pressure. Rollback requires an operator action and retained
revision history. One minikube node is a single point of failure.

## Evidence and limitations

The [runbook](k8s/RUNBOOK.md) records Aws's minikube deployment, API, Pod recovery,
and manual rollback after a nonexistent image tag. It separately records Student
4's Docker smoke test. Exact Kubernetes prediction input and recovery timing
were not supplied; a successful two-valid-image upgrade is not claimed.

The MLflow tracking server's deployment is not defined here: the compose file
mentioned in training comments is absent. Fresh training/dependency compatibility
and current CI results require verification. No cloud cluster, public ingress,
or Prometheus server is provisioned. See [cost assumptions](COST.md).
