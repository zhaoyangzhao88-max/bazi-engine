import React from "react";
import type { TimelineData } from "../types/api";

interface TimelineVisualizerProps {
  timeline: TimelineData;
}

export const TimelineVisualizer: React.FC<TimelineVisualizerProps> = ({
  timeline,
}) => {
  const dayunList = timeline.da_yun_sequence ?? [];
  const phases = timeline.phases ?? [];

  if (dayunList.length === 0) return null;

  return (
    <div className="bg-white rounded-2xl border border-amber-100 p-6 shadow-sm">
      <h3 className="text-lg font-serif font-bold text-slate-800 mb-4">
        大运时间线
      </h3>

      {/* Horizontal scroll timeline */}
      <div className="overflow-x-auto pb-4">
        <div className="flex gap-3 min-w-max">
          {dayunList.map((d: Record<string, unknown>, i: number) => {
            const phase = phases[i];
            const stem = (d.stem as string) ?? "";
            const branch = (d.branch as string) ?? "";
            const startAge = (d.start_age as number) ?? timeline.start_age + i * 10;
            const tenGod = (d.ten_god as string) ?? "";
            const description = phase
              ? ((phase as Record<string, unknown>).description as string) ?? ""
              : "";

            return (
              <div
                key={i}
                className="w-28 shrink-0 text-center space-y-1.5"
              >
                {/* Pillar */}
                <div className="bg-gradient-to-b from-amber-50 to-white border border-amber-100 rounded-xl p-3 mx-auto w-20">
                  <div className="text-lg font-serif font-bold text-slate-800">
                    {stem}
                    <br />
                    {branch}
                  </div>
                  {tenGod && (
                    <div className="text-[10px] text-cinnabar mt-1">
                      {tenGod}
                    </div>
                  )}
                </div>

                {/* Age */}
                <div className="text-[10px] text-slate-400 font-mono">
                  {startAge}-{startAge + 9}岁
                </div>

                {/* Description */}
                {description && (
                  <div className="text-[10px] text-slate-500 line-clamp-2 px-1">
                    {description}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* Transition years */}
      {timeline.key_transition_years.length > 0 && (
        <div className="mt-3 pt-3 border-t border-amber-50">
          <span className="text-[10px] text-slate-400 font-mono">
            关键转折年份:{" "}
            {timeline.key_transition_years.slice(0, 8).join(", ")}
          </span>
        </div>
      )}
    </div>
  );
};
