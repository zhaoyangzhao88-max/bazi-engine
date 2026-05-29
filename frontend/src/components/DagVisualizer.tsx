import React, { useMemo, useCallback } from "react";
import ReactFlow, {
  type Node,
  type Edge,
  Background,
  Controls,
  MarkerType,
} from "reactflow";
import "reactflow/dist/style.css";

interface DagNode {
  id: string;
  label: string;
  type?: string;
}

interface DagEdge {
  source: string;
  target: string;
  label?: string;
}

interface DagVisualizerProps {
  nodes: DagNode[];
  edges: DagEdge[];
}

export const DagVisualizer: React.FC<DagVisualizerProps> = ({
  nodes,
  edges,
}) => {
  const flowNodes: Node[] = useMemo(
    () =>
      nodes.map((n, i) => ({
        id: n.id,
        data: { label: n.label },
        position: { x: (i % 4) * 200 + 50, y: Math.floor(i / 4) * 100 + 50 },
        type: "default",
        style: {
          fontSize: 11,
          borderRadius: 8,
          border: "1px solid #e5c9a1",
          background: n.type === "raw" ? "#fef3c7" : "#fff7ed",
          padding: "6px 10px",
        },
      })),
    [nodes],
  );

  const flowEdges: Edge[] = useMemo(
    () =>
      edges.map((e, i) => ({
        id: `e-${i}`,
        source: e.source,
        target: e.target,
        label: e.label,
        type: "smoothstep",
        markerEnd: { type: MarkerType.ArrowClosed },
        style: { stroke: "#d4a574" },
        labelStyle: { fontSize: 9, fill: "#94a3b8" },
      })),
    [edges],
  );

  const onInit = useCallback(() => {}, []);

  if (nodes.length === 0) return null;

  return (
    <div className="bg-white rounded-2xl border border-amber-100 p-6 shadow-sm">
      <h3 className="text-lg font-serif font-bold text-slate-800 mb-4">
        事实推理 DAG
      </h3>
      <div className="h-80 border border-amber-50 rounded-xl overflow-hidden">
        <ReactFlow
          nodes={flowNodes}
          edges={flowEdges}
          onInit={onInit}
          fitView
          proOptions={{ hideAttribution: true }}
        >
          <Background />
          <Controls />
        </ReactFlow>
      </div>
    </div>
  );
};
