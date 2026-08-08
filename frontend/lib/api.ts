const BASE = process.env.NEXT_PUBLIC_API_BASE ?? "/api";

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "content-type": "application/json" },
    ...init,
  });
  if (!res.ok) throw new Error(`${res.status} ${await res.text()}`);
  return res.json() as Promise<T>;
}

export interface Project {
  id: string;
  name: string;
  description: string;
  status: string;
  created_at: string;
  updated_at: string;
  last_deploy: string | null;
}

export const api = {
  listProjects: () => req<Project[]>("/projects"),
  createProject: (name: string, description: string) =>
    req<Project>("/projects", {
      method: "POST",
      body: JSON.stringify({ name, description }),
    }),
  getProject: (id: string) => req<Project>(`/projects/${id}`),
  chat: (project_id: string, message: string) =>
    req<{ reply: string; history: { role: string; content: string }[] }>(
      "/chat",
      { method: "POST", body: JSON.stringify({ project_id, message }) }
    ),
  generate: (project_id: string, message: string) =>
    req<{ files: string[]; missing: string[] }>("/terraform/generate", {
      method: "POST",
      body: JSON.stringify({ project_id, message }),
    }),
  files: (id: string) =>
    req<{ files: Record<string, string> }>(`/terraform/files/${id}`),
  run: (project_id: string, command: string) =>
    req<{ command: string; returncode: number; stdout: string; stderr: string; status: string }>(
      "/terraform/run",
      { method: "POST", body: JSON.stringify({ project_id, command }) }
    ),
  apply: (project_id: string, confirm: boolean) =>
    req<{ status: string; stdout: string; stderr: string; returncode: number }>(
      "/terraform/apply",
      { method: "POST", body: JSON.stringify({ project_id, confirm }) }
    ),
  destroy: (project_id: string, confirm: boolean) =>
    req<{ status: string; stdout: string; stderr: string; returncode: number }>(
      "/terraform/destroy",
      { method: "POST", body: JSON.stringify({ project_id, confirm }) }
    ),
  outputs: (id: string) => req<{ outputs: Record<string, unknown> }>(`/outputs/${id}`),
  history: (id: string) => req<{ history: unknown[] }>(`/logs/${id}`),
};
