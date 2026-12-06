
import os
import subprocess
import sys
from pathlib import Path


def test_champion_model_integration():
    root = Path(__file__).resolve().parents[1]

    env = os.environ.copy()
    env.pop("MODEL_DIR", None)

    script = """
import json
import math
from pathlib import Path

from fastapi.testclient import TestClient
from src.app.main import app, MODEL_DIR

assert MODEL_DIR.resolve() == Path("artifacts").resolve()

metadata = json.loads(
    Path("artifacts/metadata.json").read_text()
)

client = TestClient(app)

health = client.get("/health")

assert health.status_code == 200
assert health.json()["status"] == "ok"

for key, value in metadata.items():
    assert health.json()[key] == value

customer = {
    "tenure_months": 5,
    "monthly_charges": 89.9,
    "contract": "month-to-month",
    "internet_service": "fiber",
    "support_calls": 3,
}

prediction = client.post("/predict", json=customer)

assert prediction.status_code == 200
assert 0 <= prediction.json()["churn_probability"] <= 1
assert prediction.json()["model_version"] == metadata["model_version"]

# Verify the Champion Model against Student 1's reference.
reference_customer = {
    "tenure_months": 12,
    "monthly_charges": 65.0,
    "support_calls": 1,
    "contract": "month-to-month",
    "internet_service": "fiber",
}

reference_prediction = client.post(
    "/predict", json=reference_customer
)

assert reference_prediction.status_code == 200

actual_probability = reference_prediction.json()["churn_probability"]

assert math.isclose(
    actual_probability,
    0.585124,
    rel_tol=0,
    abs_tol=0.0005,
), f"Unexpected champion prediction: {actual_probability}"

assert reference_prediction.json()["model_version"] == metadata["model_version"]
"""

    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stdout + result.stderr
