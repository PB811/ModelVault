export type Run = {
  id: string;
  name: string;
  framework: string;
  status: string;
  metrics: Record<string, number | string>;
  created_at: string;
};

export type Artifact = {
  id: string;
  name: string;
  artifact_type: string;
  version: number;
  tags: string[];
  blob_sha256: string;
  created_at: string;
};

export type ModelVersion = {
  id: string;
  version: number;
  stage: "candidate" | "staging" | "production" | "archived";
  notes: string | null;
  created_at: string;
};

export type Promotion = {
  id: string;
  model_version_id: string;
  requested_stage: string;
  status: "pending" | "approved" | "rejected";
  reason: string | null;
  created_at: string;
};

export type AuditEvent = {
  id: string;
  action: string;
  resource_type: string;
  resource_id: string;
  created_at: string;
};

export const demoRuns: Run[] = [
  {
    id: "run-sklearn-01",
    name: "fraud-baseline-ridge",
    framework: "sklearn",
    status: "completed",
    metrics: { accuracy: 0.942, f1: 0.913, latency_ms: 18 },
    created_at: "2026-06-17T10:22:00Z"
  },
  {
    id: "run-torch-07",
    name: "vision-checkpoint-epoch-14",
    framework: "pytorch",
    status: "completed",
    metrics: { accuracy: 0.961, f1: 0.934, latency_ms: 42 },
    created_at: "2026-06-17T13:48:00Z"
  },
  {
    id: "run-sklearn-02",
    name: "fraud-feature-v2",
    framework: "sklearn",
    status: "completed",
    metrics: { accuracy: 0.954, f1: 0.927, latency_ms: 21 },
    created_at: "2026-06-17T15:15:00Z"
  }
];

export const demoArtifacts: Artifact[] = [
  {
    id: "artifact-01",
    name: "model.pkl",
    artifact_type: "weights",
    version: 4,
    tags: ["sklearn", "candidate"],
    blob_sha256: "a7b3d914e1f2457e87d45f12f3c71a6bc923bd85c297bcdd9f121f9d1476a51f",
    created_at: "2026-06-17T15:16:00Z"
  },
  {
    id: "artifact-02",
    name: "checkpoint.pt",
    artifact_type: "weights",
    version: 9,
    tags: ["pytorch", "staging"],
    blob_sha256: "f86c19b31a8d43e1982c88aa0ef920d8c33d250118a5eab517a2adff7129d1ca",
    created_at: "2026-06-17T13:49:00Z"
  },
  {
    id: "artifact-03",
    name: "confusion-matrix.png",
    artifact_type: "plot",
    version: 6,
    tags: ["metrics"],
    blob_sha256: "615993b17757a9fa9d4e64562bb80db8be275fac834a07b61f368d924029fe80",
    created_at: "2026-06-17T15:16:00Z"
  }
];

export const demoModels: ModelVersion[] = [
  {
    id: "mv-11",
    version: 11,
    stage: "production",
    notes: "Approved fraud model from feature-v1 run.",
    created_at: "2026-06-16T18:10:00Z"
  },
  {
    id: "mv-12",
    version: 12,
    stage: "staging",
    notes: "PyTorch checkpoint with stronger recall.",
    created_at: "2026-06-17T13:55:00Z"
  },
  {
    id: "mv-13",
    version: 13,
    stage: "candidate",
    notes: "Feature-v2 sklearn candidate.",
    created_at: "2026-06-17T15:22:00Z"
  }
];

export const demoPromotions: Promotion[] = [
  {
    id: "approval-42",
    model_version_id: "mv-13",
    requested_stage: "production",
    status: "pending",
    reason: "F1 improved by 1.4 points with no latency regression.",
    created_at: "2026-06-17T15:25:00Z"
  }
];

export const demoAudit: AuditEvent[] = [
  {
    id: "audit-1",
    action: "artifact.uploaded",
    resource_type: "artifact_version",
    resource_id: "artifact-01",
    created_at: "2026-06-17T15:16:00Z"
  },
  {
    id: "audit-2",
    action: "model.registered",
    resource_type: "model_version",
    resource_id: "mv-13",
    created_at: "2026-06-17T15:22:00Z"
  },
  {
    id: "audit-3",
    action: "promotion.requested",
    resource_type: "promotion_request",
    resource_id: "approval-42",
    created_at: "2026-06-17T15:25:00Z"
  }
];

export async function fetchJson<T>(path: string, token: string): Promise<T> {
  const response = await fetch(`/api${path}`, {
    headers: { Authorization: `Bearer ${token}` }
  });
  if (!response.ok) {
    throw new Error(await response.text());
  }
  return response.json() as Promise<T>;
}
