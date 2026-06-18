from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx
import typer

app = typer.Typer(help="ModelVault MLOps artifact and model registry CLI.")
project_app = typer.Typer(help="Manage projects.")
run_app = typer.Typer(help="Log and inspect runs.")
artifact_app = typer.Typer(help="Upload, list, and download artifacts.")
model_app = typer.Typer(help="Register models and request promotions.")
approval_app = typer.Typer(help="Review promotion approvals.")

app.add_typer(project_app, name="project")
app.add_typer(run_app, name="run")
app.add_typer(artifact_app, name="artifact")
app.add_typer(model_app, name="model")
app.add_typer(approval_app, name="approvals")

CONFIG_PATH = Path.home() / ".modelvault" / "config.json"


def read_config() -> dict[str, Any]:
    if not CONFIG_PATH.exists():
        return {"api_url": "http://localhost:8000"}
    return json.loads(CONFIG_PATH.read_text())


def write_config(config: dict[str, Any]) -> None:
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(config, indent=2))


def client() -> httpx.Client:
    config = read_config()
    headers = {}
    if token := config.get("token"):
        headers["Authorization"] = f"Bearer {token}"
    return httpx.Client(base_url=config.get("api_url", "http://localhost:8000"), headers=headers)


def print_json(data: Any) -> None:
    typer.echo(json.dumps(data, indent=2, default=str))


@app.command()
def init(api_url: str = "http://localhost:8000") -> None:
    """Create local CLI config."""
    config = read_config()
    config["api_url"] = api_url.rstrip("/")
    write_config(config)
    typer.echo(f"Configured ModelVault API: {config['api_url']}")


@app.command()
def bootstrap(
    email: str,
    password: str = typer.Option(..., prompt=True, hide_input=True),
    org_name: str = "Demo Org",
    org_slug: str = "demo",
    name: str = "ModelVault Admin",
) -> None:
    """Create the first organization owner and store the access token."""
    with client() as api:
        response = api.post(
            "/auth/bootstrap",
            json={
                "email": email,
                "password": password,
                "org_name": org_name,
                "org_slug": org_slug,
                "name": name,
            },
        )
        response.raise_for_status()
    config = read_config()
    config["token"] = response.json()["access_token"]
    write_config(config)
    typer.echo("Bootstrap complete. Token saved.")


@app.command()
def login(email: str, password: str = typer.Option(..., prompt=True, hide_input=True)) -> None:
    """Authenticate and store the access token."""
    with client() as api:
        response = api.post("/auth/login", json={"email": email, "password": password})
        response.raise_for_status()
    config = read_config()
    config["token"] = response.json()["access_token"]
    write_config(config)
    typer.echo("Logged in.")


@app.command("whoami")
def whoami() -> None:
    with client() as api:
        response = api.get("/auth/me")
        response.raise_for_status()
        print_json(response.json())


@project_app.command("create")
def create_project(organization_id: str, name: str, slug: str, description: str | None = None) -> None:
    with client() as api:
        response = api.post(
            "/projects",
            json={
                "organization_id": organization_id,
                "name": name,
                "slug": slug,
                "description": description,
            },
        )
        response.raise_for_status()
        print_json(response.json())


@project_app.command("list")
def list_projects() -> None:
    with client() as api:
        response = api.get("/projects")
        response.raise_for_status()
        print_json(response.json())


@run_app.command("log")
def log_run(
    project_id: str,
    name: str,
    framework: str = "unknown",
    params: str = "{}",
    metrics: str = "{}",
    git_commit: str | None = None,
) -> None:
    with client() as api:
        response = api.post(
            "/runs",
            json={
                "project_id": project_id,
                "name": name,
                "framework": framework,
                "git_commit": git_commit,
                "params": json.loads(params),
                "metrics": json.loads(metrics),
            },
        )
        response.raise_for_status()
        print_json(response.json())


@artifact_app.command("upload")
def upload_artifact(
    project_id: str,
    path: Path,
    name: str | None = None,
    run_id: str | None = None,
    artifact_type: str = "artifact",
    tags: str = "[]",
    metadata: str = "{}",
) -> None:
    with path.open("rb") as file_handle, client() as api:
        response = api.post(
            "/artifacts",
            data={
                "project_id": project_id,
                "name": name or path.name,
                "artifact_type": artifact_type,
                "run_id": run_id or "",
                "tags_json": tags,
                "metadata_json": metadata,
            },
            files={"file": (path.name, file_handle)},
        )
        response.raise_for_status()
        print_json(response.json())


@artifact_app.command("list")
def list_artifacts(project_id: str) -> None:
    with client() as api:
        response = api.get("/artifacts", params={"project_id": project_id})
        response.raise_for_status()
        print_json(response.json())


@artifact_app.command("download")
def download_artifact(artifact_version_id: str, output: Path) -> None:
    with client() as api:
        response = api.get(f"/artifacts/{artifact_version_id}/download")
        response.raise_for_status()
        output.write_bytes(response.content)
    typer.echo(f"Saved {output}")


@model_app.command("register")
def register_model(project_id: str, model_name: str, artifact_version_id: str, notes: str | None = None) -> None:
    with client() as api:
        response = api.post(
            "/models/register",
            json={
                "project_id": project_id,
                "model_name": model_name,
                "artifact_version_id": artifact_version_id,
                "notes": notes,
            },
        )
        response.raise_for_status()
        print_json(response.json())


@model_app.command("list")
def list_model_versions(project_id: str) -> None:
    with client() as api:
        response = api.get("/models", params={"project_id": project_id})
        response.raise_for_status()
        print_json(response.json())


@model_app.command("promote-request")
def promote_request(model_version_id: str, stage: str, reason: str | None = None) -> None:
    with client() as api:
        response = api.post(
            "/models/promotion-requests",
            json={"model_version_id": model_version_id, "requested_stage": stage, "reason": reason},
        )
        response.raise_for_status()
        print_json(response.json())


@approval_app.command("list")
def list_approvals(status: str | None = None) -> None:
    params = {"status": status} if status else None
    with client() as api:
        response = api.get("/approvals", params=params)
        response.raise_for_status()
        print_json(response.json())


@approval_app.command("approve")
def approve(request_id: str, note: str | None = None) -> None:
    with client() as api:
        response = api.post(f"/approvals/{request_id}/approve", json={"decision_note": note})
        response.raise_for_status()
        print_json(response.json())


@approval_app.command("reject")
def reject(request_id: str, note: str | None = None) -> None:
    with client() as api:
        response = api.post(f"/approvals/{request_id}/reject", json={"decision_note": note})
        response.raise_for_status()
        print_json(response.json())
