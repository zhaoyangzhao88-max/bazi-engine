import React, { useState } from "react";
import type { SchoolConclusionEntry } from "../types/api";

interface ControversyPanelProps {
  schoolsMap: Record<string, SchoolConclusionEntry[]>;
}

export const ControversyPanel: React.FC<ControversyPanelProps> = ({
  schoolsMap,
}) => {
  const schoolNames = Object.keys(schoolsMap);
  const [activeSchool, setActiveSchool] = useState(schoolNames[0] ?? "");

  if (schoolNames.length === 0) return null;

  const activeConclusions = schoolsMap[activeSchool] ?? [];

  return (
    <div className="bg-white rounded-2xl border border-amber-100 p-6 shadow-sm">
      <h3 className="text-lg font-serif font-bold text-slate-800 mb-4">
        四家学派分歧记录
      </h3>

      {/* School tabs */}
      <div className="flex gap-2 mb-4 flex-wrap">
        {schoolNames.map((name) => (
          <button
            key={name}
            onClick={() => setActiveSchool(name)}
            className={`text-xs px-3 py-1.5 rounded-full border transition ${
              activeSchool === name
                ? "bg-cinnabar text-white border-cinnabar"
                : "bg-white text-slate-600 border-amber-100 hover:border-amber-300"
            }`}
          >
            {name}
            <span className="ml-1 opacity-60">
              ({(schoolsMap[name] ?? []).length})
            </span>
          </button>
        ))}
      </div>

      {/* Conclusions for active school */}
      <div className="space-y-2 max-h-64 overflow-y-auto">
        {activeConclusions.length === 0 ? (
          <p className="text-xs text-slate-400">该学派无匹配结论</p>
        ) : (
          activeConclusions.map((c, i) => (
            <div
              key={i}
              className="flex items-start gap-3 p-2.5 bg-slate-50 rounded-lg"
            >
              <span
                className={`text-[10px] font-mono font-bold px-1.5 py-0.5 rounded ${
                  c.confidence >= 0.7
                    ? "bg-emerald-100 text-emerald-700"
                    : c.confidence >= 0.4
                      ? "bg-amber-100 text-amber-700"
                      : "bg-slate-100 text-slate-500"
                }`}
              >
                {(c.confidence * 100).toFixed(0)}%
              </span>
              <div className="flex-1 min-w-0">
                <div className="text-xs font-medium text-slate-700 truncate">
                  {c.rule_name}
                </div>
                {c.text && (
                  <p className="text-[11px] text-slate-400 mt-0.5 line-clamp-1">
                    {c.text}
                  </p>
                )}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
};
