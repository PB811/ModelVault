"""Example PyTorch checkpoint logger.

Run after API bootstrap/login:
  python examples/pytorch/train.py --project-id <project-id> --token <token>
"""

import argparse
import json
import tempfile
from pathlib import Path

import httpx
import torch


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--api-url", default="http://localhost:8000")
    parser.add_argument("--project-id", required=True)
    parser.add_argument("--token", required=True)
    args = parser.parse_args()

    model = torch.nn.Sequential(torch.nn.Linear(4, 8), torch.nn.ReLU(), torch.nn.Linear(8, 3))
    metrics = {"accuracy": 0.91, "f1": 0.89, "loss": 0.24}

    headers = {"Authorization": f"Bearer {args.token}"}
    with httpx.Client(base_url=args.api_url, headers=headers) as client:
        run = client.post(
            "/runs",
            json={
                "project_id": args.project_id,
                "name": "torch-demo-checkpoint",
                "framework": "pytorch",
                "params": {"layers": 3},
                "metrics": metrics,
            },
        )
        run.raise_for_status()

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "checkpoint.pt"
            torch.save({"model_state": model.state_dict(), "metrics": metrics}, path)
            with path.open("rb") as handle:
                artifact = client.post(
                    "/artifacts",
                    data={
                        "project_id": args.project_id,
                        "run_id": run.json()["id"],
                        "name": "checkpoint.pt",
                        "artifact_type": "weights",
                        "tags_json": json.dumps(["pytorch", "checkpoint"]),
                        "metadata_json": json.dumps({"metrics": metrics}),
                    },
                    files={"file": ("checkpoint.pt", handle)},
                )
                artifact.raise_for_status()
                print(json.dumps({"run": run.json(), "artifact": artifact.json()}, indent=2))


if __name__ == "__main__":
    main()
