import React, { useState, useEffect, useMemo } from "react";
import { useSSE } from "../hooks/useSSE";
import { buildStreamUrl } from "../api/client";
import type {
  BaziInferenceResponse,
  SSEStepEvent,
  SchoolConclusionEntry,
} from "../types/api";
import { ConclusionsPanel } from "../components/ConclusionsPanel";
import { ControversyPanel } from "../components/ControversyPanel";
import { TimelineVisualizer } from "../components/TimelineVisualizer";
import { CounselorNarrativePanel } from "../components/CounselorNarrativePanel";
import { DeepSeekReportPanel } from "../components/DeepSeekReportPanel";
import { governanceBandLabel } from "../utils/adapters";

interface InferenceDashboardProps {
  inputData: Record<string, unknown> | null;
  userName: string;
  resultData: BaziInferenceResponse | null;
}

const STEP_LABELS: Record<number, string> = {
  1: "[步骤一] 天文真太阳时定位纠偏",
  2: "[步骤二] 学术分界参数调和",
  3: "[步骤三] 八字格局共振排盘",
  4: "[步骤四] 紫微斗数十二宫垣叠盘",
  5: "[步骤五] 能量曲线平滑构建",
  6: "[步骤六] 报告生成与治理核查",
};

export const InferenceDashboard: React.FC<InferenceDashboardProps> = ({
  inputData,
  userName,
  resultData,
}) => {
  // SSE step state
  const [activeStep, setActiveStep] = useState(0);
  const [logMessages, setLogMessages] = useState<string[]>([]);
  const [sseComplete, setSseComplete] = useState(false);

  // Data from SSE events
  const [chartInfo, setChartInfo] = useState({
    four_pillars: "",
    day_stem: "",
    month_branch: "",
    strength: "",
    yong_shen: "",
  });
  const [schoolsMap, setSchoolsMap] = useState<
    Record<string, SchoolConclusionEntry[]>
  >({});
  const [timelineData, setTimelineData] = useState<Record<string, unknown> | null>(null);
  const [governanceScore, setGovernanceScore] = useState<number | null>(null);
  const [governanceBand, setGovernanceBand] = useState("");

  // Build SSE URL
  const sseUrl = useMemo(() => {
    if (!inputData) return null;
    return buildStreamUrl({
      name: (inputData.name as string) ?? "",
      gender: (inputData.gender as "male" | "female") ?? "male",
      birth_year: (inputData.birth_year as number) ?? 1990,
      birth_month: (inputData.birth_month as number) ?? 1,
      birth_day: (inputData.birth_day as number) ?? 1,
      birth_hour: (inputData.birth_hour as number) ?? 0,
      birth_minute: (inputData.birth_minute as number) ?? 0,
      birthPlace: (inputData.birthPlace as string) ?? "",
    });
  }, [inputData]);

  // SSE event handler
  const handleSSEEvent = (event: SSEStepEvent) => {
    if (event.status === "running") {
      setActiveStep(event.step);
      setLogMessages((prev) => [...prev.slice(-4), `>> ${event.label}`]);
    }

    if (event.status === "done") {
      setActiveStep(event.step);
      setLogMessages((prev) => [...prev.slice(-4), `[done] ${event.label}`]);

      if (event.step === 2) {
        setChartInfo((prev) => ({
          ...prev,
          four_pillars: (event.four_pillars as string) ?? "",
          day_stem: (event.day_stem as string) ?? "",
          month_branch: (event.month_branch as string) ?? "",
        }));
      }

      if (event.step === 3) {
        if (event.schools_map) {
          setSchoolsMap(
            event.schools_map as Record<string, SchoolConclusionEntry[]>,
          );
        }
        setChartInfo((prev) => ({
          ...prev,
          strength: (event.strength as string) ?? "",
          yong_shen: (event.yong_shen as string) ?? "",
        }));
      }

      if (event.step === 5 && event.timeline) {
        setTimelineData(event.timeline as Record<string, unknown>);
      }

      if (event.step === 6) {
        setGovernanceScore(
          (event.governance_score as number) ?? null,
        );
        setGovernanceBand((event.band as string) ?? "");
      }
    }

    if (event.status === "error") {
      setLogMessages((prev) => [
        ...prev.slice(-4),
        `[error] ${event.label}: ${event.error ?? "unknown"}`,
      ]);
    }

    if (event.status === "complete") {
      setSseComplete(true);
    }
  };

  useSSE({
    url: sseUrl,
    onEvent: handleSSEEvent,
    onError: () => {
      setLogMessages((prev) => [...prev.slice(-4), "[error] SSE connection lost"]);
    },
  });

  // Determine if all steps done
  const allDone = sseComplete || activeStep >= 6;

  return (
    <div className="max-w-6xl mx-auto px-4 py-8 space-y-8">
      {/* Header */}
      <header className="text-center space-y-2 border-b border-amber-100 pb-6">
        <h1 className="text-2xl font-serif font-bold text-slate-900 tracking-widest">
          {userName} — 命理推演报告
        </h1>
        {chartInfo.four_pillars && (
          <p className="text-sm text-slate-500 font-mono">
            {chartInfo.four_pillars}
            {chartInfo.strength && ` | ${chartInfo.strength}`}
            {chartInfo.yong_shen && ` | 用神: ${chartInfo.yong_shen}`}
          </p>
        )}
      </header>

      {/* Step progress tracker */}
      <div className="bg-white rounded-2xl border border-amber-100 p-5 shadow-sm">
        <h3 className="text-xs text-slate-400 font-mono mb-3 tracking-wider uppercase">
          推理进度
        </h3>
        <div className="grid grid-cols-6 gap-2 mb-4">
          {[1, 2, 3, 4, 5, 6].map((step) => {
            const isActive = step === activeStep;
            const isDone = step < activeStep || allDone;
            return (
              <div
                key={step}
                className={`h-2 rounded-full transition-all ${
                  isDone
                    ? "bg-cinnabar"
                    : isActive
                      ? "bg-amber-400 animate-pulse"
                      : "bg-slate-100"
                }`}
              />
            );
          })}
        </div>
        <div className="space-y-1 font-mono text-xs text-slate-500 max-h-32 overflow-y-auto">
          {logMessages.map((msg, i) => (
            <div key={i} className="leading-relaxed">
              {msg}
            </div>
          ))}
        </div>
        {governanceScore !== null && (
          <div className="mt-3 text-xs text-slate-400">
            治理评分: {governanceScore} ({governanceBandLabel(governanceBand)})
          </div>
        )}
      </div>

      {/* Results panels — shown after SSE completes */}
      {allDone && resultData && (
        <div className="space-y-6 animate-fade-in-up">
          {/* Conclusions */}
          <ConclusionsPanel
            conclusions={resultData.conclusions}
            matchedCount={resultData.matched_count}
            resolvedCount={resultData.resolved_count}
          />

          {/* School controversy */}
          {Object.keys(schoolsMap).length > 0 && (
            <ControversyPanel schoolsMap={schoolsMap} />
          )}

          {/* Timeline */}
          {resultData.timeline &&
            resultData.timeline.da_yun_sequence.length > 0 && (
              <TimelineVisualizer timeline={resultData.timeline} />
            )}

          {/* DeepSeek report */}
          <DeepSeekReportPanel
            chartInfo={chartInfo}
            conclusions={resultData.conclusions}
          />
        </div>
      )}

      {/* Fallback: show conclusions from sync response even without SSE */}
      {allDone && !resultData && (
        <div className="text-center text-slate-400 py-12 font-serif">
          推理引擎未返回数据，请检查后端服务是否运行。
        </div>
      )}
    </div>
  );
};
