import type { InteractionEntry } from "../types";

/** Normalize API interaction_log payloads for safe UI rendering. */
export function normalizeInteractionLog(raw: unknown): InteractionEntry[] {
  if (!Array.isArray(raw)) return [];
  return raw.map((entry) => {
    const e = entry as Record<string, unknown>;
    return {
      timestamp: typeof e.timestamp === "string" ? e.timestamp : "",
      step: typeof e.step === "string" ? e.step : "unknown",
      node: typeof e.node === "string" ? e.node : "",
      agent: typeof e.agent === "string" ? e.agent : null,
      direction:
        e.direction === "in" || e.direction === "out" || e.direction === "internal"
          ? e.direction
          : "internal",
      data:
        e.data && typeof e.data === "object" && !Array.isArray(e.data)
          ? (e.data as Record<string, unknown>)
          : {},
    };
  });
}
