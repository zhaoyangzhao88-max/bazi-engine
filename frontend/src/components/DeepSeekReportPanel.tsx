import React, { useState } from "react";
import { fetchDeepSeekReport } from "../api/client";
import type { InferenceConclusion } from "../types/api";
import { conclusionsToDeepSeekPrompt } from "../utils/adapters";

interface DeepSeekReportPanelProps {
  chartInfo: {
    four_pillars: string;
    day_stem: string;
    month_branch: string;
    strength: string;
    yong_shen: string;
  };
  conclusions: InferenceConclusion[];
}

export const DeepSeekReportPanel: React.FC<DeepSeekReportPanelProps> = ({
  chartInfo,
  conclusions,
}) => {
  const [report, setReport] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleGenerate = async () => {
    setLoading(true);
    setError(null);
    try {
      const narrative = await fetchDeepSeekReport({
        conclusions: conclusionsToDeepSeekPrompt(conclusions),
        chart_info: {
          four_pillars: chartInfo.four_pillars,
          day_stem: chartInfo.day_stem,
          month_branch: chartInfo.month_branch,
          strength: chartInfo.strength,
          yong_shen: chartInfo.yong_shen,
        },
      });
      setReport(narrative);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "DeepSeek 服务异常",
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="bg-white rounded-2xl border border-amber-100 p-6 shadow-sm">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-serif font-bold text-slate-800">
          DeepSeek 共情流报告
        </h3>
        {!report && (
          <button
            onClick={handleGenerate}
            disabled={loading}
            className="text-xs px-4 py-2 bg-cinnabar text-white rounded-full hover:bg-[#7a2218] transition disabled:opacity-50"
          >
            {loading ? "生成中..." : "生成报告"}
          </button>
        )}
      </div>

      {error && (
        <div className="text-xs text-red-500 mb-3">{error}</div>
      )}

      {loading && !report && (
        <div className="flex items-center gap-2 text-sm text-slate-400">
          <span className="w-2 h-2 rounded-full bg-amber-400 animate-pulse" />
          DeepSeek 正在生成温暖的人生建议...
        </div>
      )}

      {report && (
        <div className="space-y-3 font-serif text-sm text-slate-700 leading-relaxed">
          {report
            .split("\n")
            .filter((p) => p.trim())
            .map((p, i) => (
              <p key={i}>{p}</p>
            ))}
        </div>
      )}

      {!report && !loading && !error && (
        <p className="text-xs text-slate-400">
          点击"生成报告"按钮，DeepSeek 将基于推理结论生成温暖的共情叙事。
        </p>
      )}
    </div>
  );
};
