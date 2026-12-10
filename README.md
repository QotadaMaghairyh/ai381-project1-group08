# AI381 Project Part 1 — Group 08

A churn prediction service with model training and MLflow tracking, a manual
promotion gate, FastAPI inference, Docker packaging, GitHub Actions, and local
Kubernetes deployment. The service loads the packaged champion model at startup;
inference does not require a running MLflow server.

## Prerequisites

- Run commands from the repository root in Bash (Linux or WSL2).
- For the published image: Docker with Linux containers, registry access, and
  host port 8000 available. Docker Desktop users need WSL integration enabled.
- For native development/tests: Python 3.11, pip, and virtual environment support.
- For Kubernetes: kubectl, minikube, and sufficient free host memory. See the
  [runbook](k8s/RUNBOOK.md) before starting; a 2 GiB node is only a minimal trial.

Run commands individually and stop on unexpected failures. The examples below
were reviewed against repository files; they were not rerun for this update.

## One-command Docker startup

With Docker running, start the published image used in the reported tests:

```bash
docker run --rm -p 127.0.0.1:8000:8000 ghcr.io/qotadamaghairyh/ai381-project1-group08:sha-95add8cd73b533f72d2c52fdd17fb86293c78f5f
```

This pulls the image if necessary, runs in the foreground, and exposes the API
only on the local host. Run the requests below in another terminal. Ctrl+C
stops the container; `--rm` removes it afterward. The SHA-based tag names a source
commit; it is not an image digest. Future releases need separately verified tags.

To build the current checkout manually instead:

```bash
docker build -t ai381-group08:local .
docker run --rm -p 127.0.0.1:8000:8000 ai381-group08:local
```

Choose one startup method at a time to avoid a port conflict.

## Native FastAPI startup

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m uvicorn src.app.main:app --host 0.0.0.0 --port 8000
```

The final command starts the API and binds all interfaces; use a trusted local
environment. The application defaults to `artifacts/` when `MODEL_DIR` is unset.
Run from the repository root and ensure any existing `MODEL_DIR` points to the
intended model and metadata. Committed artifacts are sufficient for inference;
training is not a startup prerequisite. Fresh dependency installation has not
been verified during this documentation update.

## API examples

```bash
curl --fail-with-body -i http://127.0.0.1:8000/health
curl --fail-with-body -i http://127.0.0.1:8000/predict \
  -H 'Content-Type: application/json' \
  --data-binary '{"tenure_months":12,"monthly_charges":65,"support_calls":1,"contract":"month-to-month","internet_service":"fiber"}'
```

`/health` returns status and model metadata. `/predict` returns
`churn_probability` and `model_version`; invalid inputs are validated by FastAPI.
The reference request above returned probability `0.585` in Student 4's reported
Docker smoke test. Aws's Kubernetes request returned `0.679`, but its request
values were not supplied, so these are not comparable payloads. See the
[verified results](k8s/RUNBOOK.md#8-verified-test-results--2026-12-10).
Interactive API documentation is at `/docs`; Prometheus metrics are at `/metrics`.
No Prometheus server is deployed by this repository.

## Testing

After activating the environment and installing development dependencies:

```bash
ruff check src tests scripts
pytest -v
```

The repository contains 14 test functions covering data, model, API, and champion
integration behavior. Fixtures train a temporary model; the champion integration
test separately checks committed artifacts and the reference prediction. A test
count is not proof that the current environment passes; inspect actual results.

## Training and promotion — manual

The MLflow workflow requires a separately configured tracking server and artifact
access. The scripts default to `http://localhost:5000`, experiment `churn`, and
`data/churn_v1.csv`. Set `MLFLOW_TRACKING_URI` if the server uses another address.
The referenced `docker-compose.mlflow.yml` is absent; no working server startup
command or fresh training execution is claimed here. The pinned MLflow version
and training API compatibility still need an end-to-end check.

With that environment verified, the repository entry points are:

```bash
python -m src.train.train_mlflow
python scripts/promote.py
```

Training records three candidates, metrics, signatures, and lineage. Promotion
selects the best eligible F1 with p95 latency at most 25 ms and requires at least
0.005 F1 improvement over the existing champion. Rejection returns exit code 1;
do not treat it as a successful promotion. Successful promotion registers the
champion and overwrites `artifacts/model.joblib`, `metadata.json`, and
`champion.json`. Review artifact changes before packaging a new image. See
[model selection](MODEL_SELECTION.md) for rationale.

## Automation and Kubernetes

GitHub Actions runs lint/tests, builds the Docker image, and runs Trivy for PRs
targeting main and pushes to main. Publishing to GHCR occurs only on pushes to
main, using `sha-<commit>` and `<commit>` tags. Trivy reports HIGH/CRITICAL
findings with `--ignore-unfixed` and `--exit-code 0`; vulnerability findings do
not block publication. Latest workflow success must be checked in GitHub Actions.

Training, promotion, artifact integration, and Kubernetes deployment/rollback
are manual; CI does not execute them. The [Kubernetes runbook](k8s/RUNBOOK.md)
contains startup, deployment, diagnostics, recovery, rollback, and cleanup.
Aws reported two ready replicas, API responses, Pod replacement, and manual
rollback after an invalid image update on his minikube environment. This was
not a successful two-valid-version upgrade or a test on Student 4's laptop.

## Documentation

- [Architecture and workflow](ARCHITECTURE.md)
- [Resource assumptions and cost considerations](COST.md)
- [Deployment, recovery, rollback, and test evidence](k8s/RUNBOOK.md)
- [Model selection and promotion thresholds](MODEL_SELECTION.md)
