/**
 * API Client — Unified endpoints for the BaZi Engine backend.
 */

import type { BaziIntakePayload, BaziInferenceResponse } from "../types/api";

const INFERENCE_URL = "/api/inference";

export class InferenceClientError extends Error {
  constructor(
    message: string,
    public readonly status?: number,
    public readonly body?: unknown,
  ) {
    super(message);
    this.name = "InferenceClientError";
  }
}

/**
 * POST /api/inference — Full synchronous inference.
 */
export async function runInference(
  payload: BaziIntakePayload,
): Promise<BaziInferenceResponse> {
  let response: Response;

  try {
    response = await fetch(INFERENCE_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  } catch (err) {
    throw new InferenceClientError(
      `网络请求失败: ${err instanceof Error ? err.message : "未知网络错误"}`,
    );
  }

  if (!response.ok) {
    let detail = "";
    try {
      const errorBody = await response.json();
      detail = errorBody?.detail ?? JSON.stringify(errorBody);
    } catch {
      detail = await response.text().catch(() => "");
    }
    throw new InferenceClientError(
      `推理服务返回错误 (${response.status})${detail ? `: ${detail}` : ""}`,
      response.status,
      detail,
    );
  }

  const data = await response.json();
  return data as BaziInferenceResponse;
}

/**
 * Build SSE stream URL for progressive inference.
 */
export function buildStreamUrl(payload: BaziIntakePayload): string {
  const params = new URLSearchParams({
    name: payload.name,
    gender: payload.gender,
    birth_year: String(payload.birth_year),
    birth_month: String(payload.birth_month),
    birth_day: String(payload.birth_day),
    birth_hour: String(payload.birth_hour),
    birth_minute: String(payload.birth_minute),
    birthPlace: payload.birthPlace,
  });
  return `/api/inference/stream?${params.toString()}`;
}

/**
 * POST /api/llm/analyze — DeepSeek empathetic narrative.
 */
export async function fetchDeepSeekReport(payload: {
  rule_name?: string;
  conclusions: Record<string, unknown>[];
  chart_info: Record<string, unknown>;
}): Promise<string> {
  const res = await fetch("/api/llm/analyze", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(`DeepSeek 请求失败: ${res.status}`);
  const data = await res.json();
  return data.narrative ?? "";
}
