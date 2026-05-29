import React from "react";
import type { InferenceConclusion } from "../types/api";

interface ConclusionsPanelProps {
  conclusions: InferenceConclusion[];
  matchedCount: number;
  resolvedCount: number;
}

export const ConclusionsPanel: React.FC<ConclusionsPanelProps> = ({
  conclusions,
  matchedCount,
  resolvedCount,
}) => {
  if (!conclusions.length) {
    return (
      <div className="bg-white rounded-2xl border border-amber-100 p-6 shadow-sm">
        <h3 className="text-lg font-serif font-bold text-slate-800 mb-2">
          推理结论
        </h3>
        <p className="text-sm text-slate-400">无匹配规则结论</p>
      </div>
    );
  }

  // Sort by confidence descending
  const sorted = [...conclusions].sort((a, b) => b.confidence - a.confidence);

  return (
    <div className="bg-white rounded-2xl border border-amber-100 p-6 shadow-sm">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-serif font-bold text-slate-800">
          推理结论
        </h3>
        <span className="text-xs text-slate-400 font-mono">
          匹配 {matchedCount} | 解析 {resolvedCount} | 共{" "}
          {conclusions.length} 条
        </span>
      </div>

      <div className="space-y-3 max-h-96 overflow-y-auto">
        {sorted.map((c, i) => (
          <div
            key={i}
            className="p-3 bg-amber-50/40 rounded-xl border border-amber-50 hover:border-amber-200 transition"
          >
            <div className="flex items-start justify-between gap-3">
              <div className="flex-1 min-w-0">
                <div className="text-sm font-medium text-slate-800 truncate">
                  {c.rule_name || `Rule #${i + 1}`}
                </div>
                {c.texts.length > 0 && (
                  <p className="text-xs text-slate-500 mt-1 line-clamp-2">
                    {c.texts[0]}
                  </p>
                )}
                {c.schools.length > 0 && (
                  <div className="flex gap-1 mt-1.5 flex-wrap">
                    {c.schools.map((s, j) => (
                      <span
                        key={j}
                        className="text-[10px] px-1.5 py-0.5 bg-white rounded border border-amber-100 text-slate-500"
                      >
                        {s}
                      </span>
                    ))}
                  </div>
                )}
              </div>
              <div className="text-right shrink-0">
                <div
                  className={`text-xs font-mono font-bold ${
                    c.confidence >= 0.7
                      ? "text-emerald-600"
                      : c.confidence >= 0.4
                        ? "text-amber-600"
                        : "text-slate-400"
                  }`}
                >
                  {(c.confidence * 100).toFixed(0)}%
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
