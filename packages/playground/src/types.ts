/**
 * Shared TypeScript types for the Psyche playground.
 */

import type { TraitName, AgentKey } from "./agents/config";

export type { TraitName, AgentKey };

export type CouncilStatus = "idle" | "running" | "complete";

export interface AgentMessage {
  traitName: TraitName;
  content: string;
  done: boolean;
}

export interface CouncilState {
  status: CouncilStatus;
  messages: Partial<Record<TraitName, AgentMessage>>;
  synthesis: string | null;
}

/** Interaction trace — data passed between graph nodes, modifiers, and LLM calls. */
export type InteractionStep =
  | "council_start"
  | "node_enter"
  | "subgraph"
  | "llm_request"
  | "llm_response"
  | "modifier"
  | "node_exit"
  | "node_error"
  | "council_complete";

export interface InteractionEntry {
  timestamp: string;
  step: InteractionStep | string;
  node: string;
  agent: string | null;
  direction: "in" | "out" | "internal";
  data: Record<string, unknown>;
}

export interface LlmMessage {
  role: string;
  content: string;
}
