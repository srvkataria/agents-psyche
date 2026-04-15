/**
 * Shared TypeScript types for the Psyche playground.
 */

import type { TraitName, AgentKey } from "./agents/config";

export type { TraitName, AgentKey };

export type CouncilStatus = "idle" | "running" | "complete";

export interface AgentMessage {
  traitName: TraitName;
  content: string;
  /** Whether the agent has finished typing */
  done: boolean;
}

export interface CouncilState {
  status: CouncilStatus;
  messages: Partial<Record<TraitName, AgentMessage>>;
  synthesis: string | null;
  activeScenarioId: string;
}
