/**
 * Data adapters — Transform backend response for frontend components.
 */

import type { BaziInferenceResponse, InferenceConclusion } from "../types/api";

/**
 * Group conclusions by school for the ControversyPanel.
 */
export function groupBySchool(
  schoolsMap: Record<string, { rule_name: string; confidence: number; text: string }[]>,
): Record<string, { rule_name: string; confidence: number; text: string }[]> {
  return schoolsMap;
}

/**
 * Extract chart summary string from response.
 */
export function formatChartSummary(res: BaziInferenceResponse): string {
  const parts: string[] = [];
  if (res.four_pillars) parts.push(res.four_pillars);
  if (res.strength) parts.push(res.strength);
  if (res.yong_shen) parts.push(`用神: ${res.yong_shen}`);
  return parts.join(" | ");
}

/**
 * Build a brief text summary of conclusions for the DeepSeek prompt.
 */
export function conclusionsToDeepSeekPrompt(
  conclusions: InferenceConclusion[],
): Record<string, unknown>[] {
  return conclusions.slice(0, 10).map((c) => ({
    text: c.texts[0] ?? c.rule_name,
    confidence: c.confidence,
  }));
}

/**
 * Format governance band to Chinese label.
 */
export function governanceBandLabel(band: string): string {
  const map: Record<string, string> = {
    healthy: "健康",
    caution: "注意",
    warning: "警告",
    intervention: "需干预",
  };
  return map[band] ?? band;
}
