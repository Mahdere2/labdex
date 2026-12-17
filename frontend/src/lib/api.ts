export type Entity = {
  id: number;
  source: string;
  kind: string;
  external_id: string;
  name: string;
};

export type FieldDiff = {
  old: unknown;
  new: unknown;
  added?: unknown[];
  removed?: unknown[];
  lines?: string[];
};

export type Change = {
  kind: "added" | "removed" | "modified";
  diff: Record<string, FieldDiff>;
  entity: Pick<Entity, "id" | "kind" | "name">;
};

export type Finding = {
  severity: "high" | "medium" | "low";
  kind: string;
  text: string;
  params: Record<string, string | number>;
  entity: Pick<Entity, "id" | "kind" | "name">;
};

export type EntityDetail = {
  entity: Entity;
  attributes: Record<string, unknown>;
  note: string;
  compose_service: {
    project: Pick<Entity, "id" | "kind" | "name">;
    service: string;
    blocks: { path: string; yaml: string }[];
    reason: string | null;
  } | null;
  related: {
    type: string;
    direction: "in" | "out";
    entity: Pick<Entity, "id" | "kind" | "name">;
  }[];
  changes: {
    scan_id: number;
    scan_started_at: string;
    kind: "added" | "removed" | "modified";
    diff: Record<string, FieldDiff>;
  }[];
  findings: Finding[];
};

export type Topology = {
  scan_id: number | null;
  nodes: Pick<Entity, "id" | "kind" | "name" | "source">[];
  edges: { from: number; to: number; type: string }[];
};

export type Scan = {
  id: number;
  started_at: string;
  finished_at: string | null;
  status: "running" | "ok" | "partial" | "failed";
  errors: string[];
  changes: number;
};

export type AuthInfo = {
  mode: "none" | "password" | "proxy";
  user: string | null;
};

export type ScheduleInfo = { interval_hours: number; next_run: string | null };

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`/api${path}`, {
    ...init,
    // The header proves the request comes from this UI (see backend app/auth.py).
    headers: { "Content-Type": "application/json", "X-Labdex-CSRF": "1" },
  });
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    // Only password mode has a login page; in proxy mode the proxy must log the user in.
    if (
      res.status === 401 &&
      body?.mode === "password" &&
      !path.startsWith("/auth/")
    ) {
      const next = location.pathname + location.search;
      location.href = `/login/?next=${encodeURIComponent(next)}`;
    }
    throw new Error(body?.detail ?? `${res.status} ${res.statusText}`);
  }
  return res.json();
}

export const api = {
  me: () => request<AuthInfo>("/auth/me"),
  login: (password: string) =>
    request("/auth/login", {
      method: "POST",
      body: JSON.stringify({ password }),
    }),
  logout: () => request("/auth/logout", { method: "POST" }),
  entities: () => request<Entity[]>("/entities"),
  entity: (id: number) => request<EntityDetail>(`/entities/${id}`),
  topology: () => request<Topology>("/topology"),
  changes: (scanId?: number) =>
    request<Change[]>(scanId ? `/changes?scan_id=${scanId}` : "/changes"),
  schedule: () => request<ScheduleInfo>("/schedule"),
  saveSchedule: (interval_hours: number) =>
    request<ScheduleInfo>("/schedule", {
      method: "PUT",
      body: JSON.stringify({ interval_hours }),
    }),
  scans: (include?: number | null) =>
    request<Scan[]>(include ? `/scans?include=${include}` : "/scans"),
  security: () => request<Finding[]>("/security"),
  scan: () =>
    request<{ id: number; status: string }>("/scans", { method: "POST" }),
  saveNote: (id: number, markdown: string) =>
    request(`/entities/${id}/note`, {
      method: "PUT",
      body: JSON.stringify({ markdown }),
    }),
};
