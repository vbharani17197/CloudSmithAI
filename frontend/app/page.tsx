"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api, Project } from "@/lib/api";

export default function Explorer() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [name, setName] = useState("");
  const [desc, setDesc] = useState("");
  const [error, setError] = useState<string | null>(null);

  const load = () =>
    api.listProjects().then(setProjects).catch((e) => setError(String(e)));
  useEffect(() => {
    load();
  }, []);

  const create = async () => {
    if (!name.trim()) return;
    try {
      await api.createProject(name, desc);
      setName("");
      setDesc("");
      load();
    } catch (e) {
      setError(String(e));
    }
  };

  return (
    <main className="max-w-3xl mx-auto p-8">
      <h1 className="text-2xl font-bold mb-1">CloudSmith AI</h1>
      <p className="text-gray-500 mb-6">Natural language to Terraform</p>

      <div className="border rounded p-4 mb-6">
        <h2 className="font-semibold mb-2">New project</h2>
        <input
          className="border rounded px-2 py-1 w-full mb-2"
          placeholder="Name"
          value={name}
          onChange={(e) => setName(e.target.value)}
        />
        <input
          className="border rounded px-2 py-1 w-full mb-2"
          placeholder="Description"
          value={desc}
          onChange={(e) => setDesc(e.target.value)}
        />
        <button
          className="bg-black text-white rounded px-4 py-1"
          onClick={create}
        >
          Create
        </button>
      </div>

      {error && <pre className="text-red-600 text-sm">{error}</pre>}

      <h2 className="font-semibold mb-2">Projects</h2>
      <ul className="space-y-2">
        {projects.map((p) => (
          <li
            key={p.id}
            className="border rounded p-3 flex justify-between items-center"
          >
            <div>
              <Link
                href={`/projects/${p.id}`}
                className="font-medium underline"
              >
                {p.name}
              </Link>
              <div className="text-xs text-gray-500">
                {p.id} · {p.status}
              </div>
            </div>
            <span className="text-xs text-gray-400">
              {p.last_deploy ?? "never deployed"}
            </span>
          </li>
        ))}
        {projects.length === 0 && (
          <li className="text-gray-400">No projects yet.</li>
        )}
      </ul>
    </main>
  );
}
