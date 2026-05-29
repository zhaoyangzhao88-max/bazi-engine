import React from "react";

interface CounselorNarrativePanelProps {
  narrative: string;
  confidence?: number;
}

export const CounselorNarrativePanel: React.FC<
  CounselorNarrativePanelProps
> = ({ narrative, confidence }) => {
  if (!narrative) return null;

  // Split narrative into paragraphs
  const paragraphs = narrative
    .split("\n")
    .filter((p) => p.trim().length > 0);

  return (
    <div className="bg-white rounded-2xl border border-amber-100 p-6 shadow-sm">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-serif font-bold text-slate-800">
          咨询师叙事
        </h3>
        {confidence !== undefined && (
          <span className="text-xs text-slate-400 font-mono">
            置信度: {(confidence * 100).toFixed(0)}%
          </span>
        )}
      </div>

      <div className="space-y-4 font-serif text-sm text-slate-700 leading-relaxed">
        {paragraphs.map((p, i) => (
          <p key={i}>{p}</p>
        ))}
      </div>
    </div>
  );
};
