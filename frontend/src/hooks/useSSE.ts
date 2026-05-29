/**
 * useSSE — Generic Server-Sent Events hook using EventSource.
 */

import { useEffect, useRef, useCallback } from "react";
import type { SSEStepEvent } from "../types/api";

interface UseSSEOptions {
  url: string | null;
  onEvent: (event: SSEStepEvent) => void;
  onError?: (error: Event) => void;
  enabled?: boolean;
}

export function useSSE({ url, onEvent, onError, enabled = true }: UseSSEOptions) {
  const eventSourceRef = useRef<EventSource | null>(null);
  const onEventRef = useRef(onEvent);
  const onErrorRef = useRef(onError);

  // Keep refs current to avoid stale closures
  onEventRef.current = onEvent;
  onErrorRef.current = onError;

  const close = useCallback(() => {
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
      eventSourceRef.current = null;
    }
  }, []);

  useEffect(() => {
    if (!enabled || !url) {
      close();
      return;
    }

    const es = new EventSource(url);
    eventSourceRef.current = es;

    es.onmessage = (event) => {
      try {
        const payload = JSON.parse(event.data) as SSEStepEvent;

        if (payload.status === "complete") {
          es.close();
        }

        onEventRef.current(payload);
      } catch (err) {
        console.error("Failed to parse SSE event:", err);
      }
    };

    es.onerror = (event) => {
      onErrorRef.current?.(event);
      es.close();
    };

    return () => {
      es.close();
      eventSourceRef.current = null;
    };
  }, [url, enabled, close]);

  return { close };
}
