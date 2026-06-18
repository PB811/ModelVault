"""Example sklearn run logger.

Run after API bootstrap/login:
  python examples/sklearn/train.py --project-id <project-id> --token <token>
"""

import argparse
import json
import tempfile
from pathlib import Path

import httpx
from sklearn.datasets import load_iris
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
import joblib


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--api-url", default="http://localhost:8000")
    parser.add_argument("--project-id", required=True)
    parser.add_argument("--token", required=True)
    args = parser.parse_args()

    x, y = load_iris(return_X_y=True)
    x_train, x_test, y_train, y_test = train_test_split(x, y, random_state=42)
    model = LogisticRegression(max_iter=300).fit(x_train, y_train)
    predictions = model.predict(x_test)
    metrics = {
        "accuracy": float(accuracy_score(y_test, predictions)),
        "f1": float(f1_score(y_test, predictions, average="macro")),
    }

    headers = {"Authorization": f"Bearer {args.token}"}
    with httpx.Client(base_url=args.api_url, headers=headers) as client:
        run = client.post(
            "/runs",
            json={
                "project_id": args.project_id,
                "name": "iris-logistic-regression",
                "framework": "sklearn",
                "params": {"max_iter": 300},
                "metrics": metrics,
            },
        )
        run.raise_for_status()

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "model.pkl"
            joblib.dump(model, path)
            with path.open("rb") as handle:
                artifact = client.post(
                    "/artifacts",
                    data={
                        "project_id": args.project_id,
                        "run_id": run.json()["id"],
                        "name": "model.pkl",
                        "artifact_type": "weights",
                        "tags_json": json.dumps(["sklearn", "iris"]),
                        "metadata_json": json.dumps({"metrics": metrics}),
                    },
                    files={"file": ("model.pkl", handle)},
                )
                artifact.raise_for_status()
                print(json.dumps({"run": run.json(), "artifact": artifact.json()}, indent=2))


if __name__ == "__main__":
    main()
