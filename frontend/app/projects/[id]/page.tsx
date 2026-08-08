"use client";

import { useEffect, useState } from "react";
import Editor from "@monaco-editor/react";
import dynamic from "next/dynamic";
const InfraGraph = dynamic(() => import("@/components/InfraGraph"), { ssr: false });
import { api } from "@/lib/api";

export default function Workspace({ params }: { params: { id: string } }) {
  const pid = params.id;
  const [message, setMessage] = useState("");
  const [chat, setChat] = useState<{ role: string; content: string }[]>([]);
  const [files, setFiles] = useState<Record<string, string>>({});
  const [active, setActive] = useState<string>("");
  const [log, setLog] = useState("");
  const [busy, setBusy] = useState(false);
  const [outputs, setOutputs] = useState<Record<string, unknown>>({});
  const [view, setView] = useState<"code" | "graph">("code");

  const refreshFiles = () =>
    api.files(pid).then((r) => {
      setFiles(r.files);
      const keys = Object.keys(r.files);
      if (keys.length && !active) setActive(keys[0]);
    });

  useEffect(() => {
    refreshFiles();
    api
      .outputs(pid)
      .then((r) => setOutputs(r.outputs))
      .catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const send = async () => {
    if (!message.trim()) return;
    setBusy(true);
    try {
      const r = await api.chat(pid, message);
      setChat(r.history);
      setMessage("");
    } catch (e) {
      setLog(String(e));
    } finally {
      setBusy(false);
    }
  };

  const generate = async () => {
    setBusy(true);
    try {
      const r = await api.generate(
        pid,
        message || "Generate the infrastructure discussed"
      );
      setLog(
        `Generated: ${r.files.join(", ")}${
          r.missing.length ? ` | missing: ${r.missing.join(", ")}` : ""
        }`
      );
      await refreshFiles();
    } catch (e) {
      setLog(String(e));
    } finally {
      setBusy(false);
    }
  };

  const run = async (cmd: string) => {
    setBusy(true);
    setLog(`Running terraform ${cmd}...`);
    try {
      const r = await api.run(pid, cmd);
      setLog(`$ terraform ${cmd}\n[exit ${r.returncode}]\n${r.stdout}\n${r.stderr}`);
    } catch (e) {
      setLog(String(e));
    } finally {
      setBusy(false);
    }
  };

  const dangerous = async (kind: "apply" | "destroy") => {
    const ok = window.confirm(
      `This will terraform ${kind} REAL cloud resources for ${pid}.\nClick OK to confirm.`
    );
    if (!ok) {
      setLog(`${kind} cancelled — confirmation required.`);
      return;
    }
    setBusy(true);
    setLog(`Running terraform ${kind}...`);
    try {
      const r =
        kind === "apply"
          ? await api.apply(pid, true)
          : await api.destroy(pid, true);
      setLog(`[${kind} ${r.status}] exit ${r.returncode}\n${r.stdout}\n${r.stderr}`);
      const o = await api.outputs(pid);
      setOutputs(o.outputs);
    } catch (e) {
      setLog(String(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <main className="grid grid-cols-2 gap-4 p-4 h-screen">
      <section className="flex flex-col border rounded p-3 overflow-hidden">
        <h2 className="font-semibold mb-2">Chat — {pid}</h2>
        <div className="flex-1 overflow-auto space-y-2 mb-2">
          {chat.map((m, i) => (
            <div key={i} className={m.role === "user" ? "text-right" : ""}>
              <span className="inline-block bg-gray-100 rounded px-2 py-1 text-sm whitespace-pre-wrap">
                {m.content}
              </span>
            </div>
          ))}
        </div>
        <textarea
          className="border rounded p-2 mb-2"
          rows={3}
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          placeholder="Describe infrastructure..."
        />
        <div className="flex gap-2">
          <button
            className="bg-black text-white rounded px-3 py-1"
            disabled={busy}
            onClick={send}
          >
            Send
          </button>
          <button
            className="bg-blue-600 text-white rounded px-3 py-1"
            disabled={busy}
            onClick={generate}
          >
            Generate TF
          </button>
        </div>
      </section>

      <section className="flex flex-col border rounded p-3 overflow-hidden">
        <div className="flex gap-1 items-center mb-2">
          <button
            onClick={() => setView("code")}
            className={`text-xs px-2 py-1 rounded ${
              view === "code" ? "bg-black text-white" : "bg-gray-100"
            }`}
          >
            Code
          </button>
          <button
            onClick={() => setView("graph")}
            className={`text-xs px-2 py-1 rounded ${
              view === "graph" ? "bg-black text-white" : "bg-gray-100"
            }`}
          >
            Graph
          </button>
          <span className="w-px h-4 bg-gray-300 mx-1" />
          {view === "code" &&
            Object.keys(files).map((f) => (
              <button
                key={f}
                onClick={() => setActive(f)}
                className={`text-xs px-2 py-1 rounded ${
                  active === f ? "bg-black text-white" : "bg-gray-100"
                }`}
              >
                {f}
              </button>
            ))}
        </div>
        <div className="flex-1 border rounded overflow-hidden mb-2">
          {view === "code" ? (
            <Editor
              height="100%"
              language="hcl"
              value={files[active] ?? ""}
              options={{ readOnly: true, minimap: { enabled: false } }}
            />
          ) : (
            <InfraGraph files={files} />
          )}
        </div>
        <div className="flex gap-1 flex-wrap mb-2">
          {["fmt", "init", "validate", "plan"].map((c) => (
            <button
              key={c}
              disabled={busy}
              onClick={() => run(c)}
              className="bg-gray-800 text-white text-xs rounded px-2 py-1"
            >
              {c}
            </button>
          ))}
          <button
            disabled={busy}
            onClick={() => dangerous("apply")}
            className="bg-green-700 text-white text-xs rounded px-2 py-1"
          >
            apply ⚠
          </button>
          <button
            disabled={busy}
            onClick={() => dangerous("destroy")}
            className="bg-red-700 text-white text-xs rounded px-2 py-1"
          >
            destroy ⚠
          </button>
        </div>
        <pre className="bg-black text-green-300 text-xs p-2 rounded h-40 overflow-auto whitespace-pre-wrap">
          {log}
        </pre>
        {Object.keys(outputs).length > 0 && (
          <div className="mt-2 text-xs">
            <strong>Outputs:</strong>
            <pre className="bg-gray-100 p-2 rounded overflow-auto">
              {JSON.stringify(outputs, null, 2)}
            </pre>
          </div>
        )}
      </section>
    </main>
  );
}
