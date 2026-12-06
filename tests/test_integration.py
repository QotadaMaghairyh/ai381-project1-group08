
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
"""

    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stdout + result.stderr
