"use client";

import { useMemo } from "react";
import ReactFlow, {
  Background,
  Controls,
  MiniMap,
  Node,
  Edge,
  Position,
  MarkerType,
} from "reactflow";
import "reactflow/dist/style.css";
import { parseTerraform, NodeCategory } from "@/lib/tfGraph";

// Color per category — muted, utilitarian, readable on light background.
const CATEGORY_STYLE: Record<NodeCategory, { bg: string; border: string }> = {
  network:  { bg: "#eef2ff", border: "#6366f1" },
  compute:  { bg: "#ecfdf5", border: "#10b981" },
  storage:  { bg: "#fff7ed", border: "#f97316" },
  database: { bg: "#fef2f2", border: "#ef4444" },
  security: { bg: "#f5f3ff", border: "#8b5cf6" },
  lb:       { bg: "#f0f9ff", border: "#0ea5e9" },
  other:    { bg: "#f9fafb", border: "#9ca3af" },
};

// Simple layered layout: group nodes by category into columns.
const COLUMN_ORDER: NodeCategory[] = [
  "network",
  "security",
  "lb",
  "compute",
  "storage",
  "database",
  "other",
];

export default function InfraGraph({ files }: { files: Record<string, string> }) {
  const { nodes, edges } = useMemo(() => {
    const parsed = parseTerraform(files);

    const colCount: Record<string, number> = {};
    const rfNodes: Node[] = parsed.nodes.map((n) => {
      const col = COLUMN_ORDER.indexOf(n.category);
      const row = colCount[n.category] ?? 0;
      colCount[n.category] = row + 1;
      const style = CATEGORY_STYLE[n.category];
      return {
        id: n.id,
        position: { x: col * 230, y: row * 90 },
        data: {
          label: (
            <div style={{ textAlign: "left" }}>
              <div style={{ fontSize: 11, color: "#6b7280" }}>{n.type}</div>
              <div style={{ fontWeight: 600, fontSize: 13 }}>{n.name}</div>
            </div>
          ),
        },
        sourcePosition: Position.Right,
        targetPosition: Position.Left,
        style: {
          background: style.bg,
          border: `1.5px solid ${style.border}`,
          borderRadius: 8,
          padding: "6px 10px",
          width: 200,
        },
      };
    });

    const rfEdges: Edge[] = parsed.edges.map((e, i) => ({
      id: `e${i}`,
      source: e.source,
      target: e.target,
      markerEnd: { type: MarkerType.ArrowClosed },
      style: { stroke: "#9ca3af" },
    }));

    return { nodes: rfNodes, edges: rfEdges };
  }, [files]);

  if (nodes.length === 0) {
    return (
      <div className="h-full flex items-center justify-center text-gray-400 text-sm">
        No resources to graph yet. Generate Terraform first.
      </div>
    );
  }

  return (
    <div className="h-full w-full">
      <ReactFlow nodes={nodes} edges={edges} fitView proOptions={{ hideAttribution: true }}>
        <Background gap={16} color="#e5e7eb" />
        <Controls showInteractive={false} />
        <MiniMap pannable zoomable />
      </ReactFlow>
    </div>
  );
}
