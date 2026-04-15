/**
 * Canonical agent configuration for the Psyche playground.
 *
 * IMPORTANT: Names, symbols, and colors here are normative.
 * Do NOT hardcode hex values in component files — always import from here.
 * Do NOT change these without updating AGENTS.md and all downstream refs.
 */

export type TraitName = "fear" | "courage" | "honesty" | "creativity" | "confidence";
export type AgentKey = TraitName | "synthesis";

/** Trait intensity values for all five traits. */
export interface TraitProfile {
  fear: number;
  courage: number;
  honesty: number;
  creativity: number;
  confidence: number;
}

export interface AgentConfig {
  traitName: AgentKey;
  name: string;
  symbol: string;
  color: string;
  /** Brief description of this agent's analytical role */
  role: string;
  /** One-line philosophical bio */
  bio: string;
  /** Full trait intensity profile (council agents only) */
  traits?: TraitProfile;
}

export const AGENTS: Record<AgentKey, AgentConfig> = {
  fear: {
    traitName: "fear",
    name: "Veil",
    symbol: "VEI",
    color: "#e05a5a",
    role: "Risk identification & irreversible consequence analysis",
    bio: "What fear pulls over perception — turns possibilities into threats.",
    traits: { fear: 0.9, courage: 0.15, honesty: 0.65, creativity: 0.3, confidence: 0.2 },
  },
  courage: {
    traitName: "courage",
    name: "Spark",
    symbol: "SPA",
    color: "#f4a23a",
    role: "Action despite uncertainty, inaction cost analysis",
    bio: "The moment before action ignites — small but necessary.",
    traits: { fear: 0.1, courage: 0.9, honesty: 0.5, creativity: 0.6, confidence: 0.85 },
  },
  honesty: {
    traitName: "honesty",
    name: "Mirror",
    symbol: "MIR",
    color: "#4fc3a1",
    role: "Knowledge gaps, epistemic integrity, missing data",
    bio: "Shows what is, not what you want to see. No distortion.",
    traits: { fear: 0.4, courage: 0.5, honesty: 0.95, creativity: 0.45, confidence: 0.5 },
  },
  creativity: {
    traitName: "creativity",
    name: "Drift",
    symbol: "DRI",
    color: "#b06ef3",
    role: "Third options, unexpected paths, reframing constraints",
    bio: "Willingness to leave the known path and see where it leads.",
    traits: { fear: 0.2, courage: 0.7, honesty: 0.6, creativity: 0.95, confidence: 0.7 },
  },
  confidence: {
    traitName: "confidence",
    name: "Anchor",
    symbol: "ANC",
    color: "#5ba8f5",
    role: "Decisive recommendation, conviction without equivocation",
    bio: "Holds position under pressure — certainty that doesn't drift.",
    traits: { fear: 0.1, courage: 0.8, honesty: 0.5, creativity: 0.4, confidence: 0.95 },
  },
  synthesis: {
    traitName: "synthesis",
    name: "Prism",
    symbol: "PRI",
    color: "#f0e060",
    role: "Final synthesis — integrates all voices into a concrete verdict",
    bio: "Takes all the distinct colors in and produces a single unified spectrum.",
  },
};

/** Ordered list of council agents (excludes Prism/synthesis). */
export const COUNCIL_AGENTS: AgentConfig[] = [
  AGENTS.fear,
  AGENTS.courage,
  AGENTS.honesty,
  AGENTS.creativity,
  AGENTS.confidence,
];

/** Canonical trait names for the five council agents. */
export const TRAIT_NAMES: TraitName[] = [
  "fear",
  "courage",
  "honesty",
  "creativity",
  "confidence",
];
