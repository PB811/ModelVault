import {
  Activity,
  Archive,
  Boxes,
  CheckCircle2,
  Database,
  GitBranch,
  KeyRound,
  PackageCheck,
  ShieldCheck,
  UploadCloud
} from "lucide-react";
import type { ReactNode } from "react";
import { useEffect, useMemo, useState } from "react";
import {
  Artifact,
  AuditEvent,
  ModelVersion,
  Promotion,
  Run,
  demoArtifacts,
  demoAudit,
  demoModels,
  demoPromotions,
  demoRuns,
  fetchJson
} from "./api";

type View = "runs" | "artifacts" | "registry" | "approvals" | "audit";

const views: { id: View; label: string }[] = [
  { id: "runs", label: "Runs" },
  { id: "artifacts", label: "Artifacts" },
  { id: "registry", label: "Registry" },
  { id: "approvals", label: "Approvals" },
  { id: "audit", label: "Audit" }
];

export function App() {
  const [activeView, setActiveView] = useState<View>("runs");
  const [projectId, setProjectId] = useState(localStorage.getItem("modelvault_project_id") || "");
  const [token, setToken] = useState(localStorage.getItem("modelvault_token") || "");
  const [runs, setRuns] = useState<Run[]>(demoRuns);
  const [artifacts, setArtifacts] = useState<Artifact[]>(demoArtifacts);
  const [models, setModels] = useState<ModelVersion[]>(demoModels);
  const [promotions, setPromotions] = useState<Promotion[]>(demoPromotions);
  const [audit, setAudit] = useState<AuditEvent[]>(demoAudit);
  const [apiState, setApiState] = useState<"demo" | "live" | "error">("demo");

  useEffect(() => {
    localStorage.setItem("modelvault_token", token);
    localStorage.setItem("modelvault_project_id", projectId);
  }, [token, projectId]);

  useEffect(() => {
    if (!token || !projectId) return;
    Promise.all([
      fetchJson<Run[]>(`/runs?project_id=${projectId}`, token),
      fetchJson<Artifact[]>(`/artifacts?project_id=${projectId}`, token),
      fetchJson<ModelVersion[]>(`/models?project_id=${projectId}`, token),
      fetchJson<Promotion[]>("/approvals?status=pending", token),
      fetchJson<AuditEvent[]>("/audit", token)
    ])
      .then(([nextRuns, nextArtifacts, nextModels, nextPromotions, nextAudit]) => {
        setRuns(nextRuns);
        setArtifacts(nextArtifacts);
        setModels(nextModels);
        setPromotions(nextPromotions);
        setAudit(nextAudit);
        setApiState("live");
      })
      .catch(() => setApiState("error"));
  }, [token, projectId]);

  const bestRun = useMemo(() => {
    return [...runs].sort((a, b) => Number(b.metrics.f1 || 0) - Number(a.metrics.f1 || 0))[0];
  }, [runs]);

  const productionModel = models.find((model) => model.stage === "production");

  return (
    <main className="shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">MV</div>
          <div>
            <strong>ModelVault</strong>
            <span>Artifact control plane</span>
          </div>
        </div>

        <nav className="nav">
          {views.map((view) => (
            <button
              key={view.id}
              className={activeView === view.id ? "active" : ""}
              onClick={() => setActiveView(view.id)}
            >
              {view.label}
            </button>
          ))}
        </nav>

        <section className="connection">
          <div className={`status-dot ${apiState}`} />
          <div>
            <strong>{apiState === "live" ? "Live API" : apiState === "error" ? "Demo fallback" : "Demo data"}</strong>
            <span>{projectId || "No project selected"}</span>
          </div>
        </section>
      </aside>

      <section className="workspace">
        <header className="topbar">
          <div>
            <p className="eyebrow">Production registry</p>
            <h1>Weights, artifacts, lineage, approvals</h1>
          </div>
          <div className="auth-strip">
            <label>
              API token
              <input value={token} onChange={(event) => setToken(event.target.value)} placeholder="Bearer token" />
            </label>
            <label>
              Project ID
              <input value={projectId} onChange={(event) => setProjectId(event.target.value)} placeholder="project id" />
            </label>
          </div>
        </header>

        <section className="metric-grid">
          <Metric icon={<Activity />} label="Best F1" value={formatMetric(bestRun?.metrics.f1)} detail={bestRun?.name || "-"} />
          <Metric icon={<Archive />} label="Artifacts" value={String(artifacts.length)} detail="content-addressed blobs" />
          <Metric icon={<PackageCheck />} label="Production" value={productionModel ? `v${productionModel.version}` : "-"} detail="active model version" />
          <Metric icon={<ShieldCheck />} label="Pending" value={String(promotions.length)} detail="promotion approvals" />
        </section>

        <section className="main-grid">
          <div className="panel primary-panel">
            <PanelHeader activeView={activeView} />
            {activeView === "runs" && <RunsTable runs={runs} />}
            {activeView === "artifacts" && <ArtifactsTable artifacts={artifacts} />}
            {activeView === "registry" && <Registry models={models} />}
            {activeView === "approvals" && <Approvals promotions={promotions} />}
            {activeView === "audit" && <AuditTrail audit={audit} />}
          </div>

          <div className="rail">
            <LineageMap />
            <CLIBox />
          </div>
        </section>
      </section>
    </main>
  );
}

function Metric({ icon, label, value, detail }: { icon: ReactNode; label: string; value: string; detail: string }) {
  return (
    <article className="metric">
      <div className="metric-icon">{icon}</div>
      <div>
        <span>{label}</span>
        <strong>{value}</strong>
        <small>{detail}</small>
      </div>
    </article>
  );
}

function PanelHeader({ activeView }: { activeView: View }) {
  const copy = {
    runs: ["Run ledger", "Compare training runs across frameworks and metrics."],
    artifacts: ["Artifact versions", "Inspect immutable blobs, tags, hashes, and version numbers."],
    registry: ["Model registry", "Promote selected model versions through controlled stages."],
    approvals: ["Approval queue", "Review promotion requests before production changes."],
    audit: ["Audit stream", "Trace who changed what across the platform."]
  } satisfies Record<View, [string, string]>;
  return (
    <div className="panel-header">
      <div>
        <p className="eyebrow">{copy[activeView][0]}</p>
        <h2>{copy[activeView][1]}</h2>
      </div>
      <button className="icon-button" aria-label="Upload artifact">
        <UploadCloud size={18} />
      </button>
    </div>
  );
}

function RunsTable({ runs }: { runs: Run[] }) {
  return (
    <div className="table">
      <div className="table-row table-head">
        <span>Run</span>
        <span>Framework</span>
        <span>F1</span>
        <span>Accuracy</span>
        <span>Status</span>
      </div>
      {runs.map((run) => (
        <div className="table-row" key={run.id}>
          <strong>{run.name}</strong>
          <span>{run.framework}</span>
          <span>{formatMetric(run.metrics.f1)}</span>
          <span>{formatMetric(run.metrics.accuracy)}</span>
          <span className="pill ok">{run.status}</span>
        </div>
      ))}
    </div>
  );
}

function ArtifactsTable({ artifacts }: { artifacts: Artifact[] }) {
  return (
    <div className="table artifacts-table">
      <div className="table-row table-head">
        <span>Name</span>
        <span>Type</span>
        <span>Version</span>
        <span>Tags</span>
        <span>Hash</span>
      </div>
      {artifacts.map((artifact) => (
        <div className="table-row" key={artifact.id}>
          <strong>{artifact.name}</strong>
          <span>{artifact.artifact_type}</span>
          <span>v{artifact.version}</span>
          <span className="tag-list">{artifact.tags.map((tag) => <b key={tag}>{tag}</b>)}</span>
          <span className="hash">{artifact.blob_sha256.slice(0, 12)}</span>
        </div>
      ))}
    </div>
  );
}

function Registry({ models }: { models: ModelVersion[] }) {
  const stages = ["candidate", "staging", "production", "archived"];
  return (
    <div className="stage-board">
      {stages.map((stage) => (
        <section key={stage} className="stage-column">
          <h3>{stage}</h3>
          {models
            .filter((model) => model.stage === stage)
            .map((model) => (
              <article className="version-card" key={model.id}>
                <strong>Version {model.version}</strong>
                <span>{model.notes || "No notes"}</span>
              </article>
            ))}
        </section>
      ))}
    </div>
  );
}

function Approvals({ promotions }: { promotions: Promotion[] }) {
  return (
    <div className="approval-list">
      {promotions.map((promotion) => (
        <article className="approval" key={promotion.id}>
          <CheckCircle2 />
          <div>
            <strong>{promotion.requested_stage} request</strong>
            <span>{promotion.reason || "No reason provided"}</span>
          </div>
          <button>Approve</button>
        </article>
      ))}
    </div>
  );
}

function AuditTrail({ audit }: { audit: AuditEvent[] }) {
  return (
    <div className="timeline">
      {audit.map((event) => (
        <article key={event.id}>
          <span />
          <div>
            <strong>{event.action}</strong>
            <small>
              {event.resource_type} / {event.resource_id}
            </small>
          </div>
        </article>
      ))}
    </div>
  );
}

function LineageMap() {
  return (
    <section className="panel lineage">
      <div className="mini-header">
        <GitBranch size={18} />
        <strong>Lineage</strong>
      </div>
      <div className="lineage-map" aria-label="Model lineage visualization">
        <div className="node dataset">dataset</div>
        <div className="node run">run</div>
        <div className="node artifact">artifact</div>
        <div className="node model">model</div>
        <div className="connector one" />
        <div className="connector two" />
        <div className="connector three" />
      </div>
    </section>
  );
}

function CLIBox() {
  return (
    <section className="panel cli-box">
      <div className="mini-header">
        <KeyRound size={18} />
        <strong>CLI flow</strong>
      </div>
      <code>modelvault run log --framework sklearn</code>
      <code>modelvault artifact upload model.pkl</code>
      <code>modelvault model promote-request mv-13 production</code>
      <div className="storage-strip">
        <Database size={16} />
        <span>Postgres metadata</span>
        <Boxes size={16} />
        <span>MinIO blobs</span>
      </div>
    </section>
  );
}

function formatMetric(value: unknown) {
  if (typeof value !== "number") return "-";
  return value.toFixed(3);
}
