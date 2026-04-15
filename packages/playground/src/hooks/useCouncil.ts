/**
 * useCouncil — orchestrates the council simulation for the playground.
 *
 * In mock mode (default): staggered reveal of pre-written scenario responses.
 * In live mode (VITE_USE_LIVE_API=true): calls the LangGraph API.
 *
 * Agents are revealed sequentially with a stagger delay to simulate
 * parallel processing becoming visible one-by-one.
 */

import { useState, useCallback, useRef } from "react";
import { COUNCIL_AGENTS } from "../agents/config";
import { scenarios } from "../agents/scenarios";
import type { TraitName, CouncilStatus } from "../types";

/** How long to wait before showing each agent's response (ms). */
const AGENT_STAGGER_MS = 600;

/** How long after all agents to show Prism synthesis (ms). */
const SYNTHESIS_DELAY_MS = 800;

export interface CouncilHookState {
  status: CouncilStatus;
  activeScenarioId: string;
  visibleAgents: TraitName[];
  doneAgents: Set<TraitName>;
  synthVisible: boolean;
  synthesis: string | null;
  activeAgents: Set<TraitName>;
}

export interface CouncilHookActions {
  selectScenario: (id: string) => void;
  runCouncil: () => void;
  markAgentDone: (traitName: TraitName) => void;
}

export function useCouncil(): [CouncilHookState, CouncilHookActions] {
  const [status, setStatus] = useState<CouncilStatus>("idle");
  const [activeScenarioId, setActiveScenarioId] = useState<string>(scenarios[0]?.id ?? "");
  const [visibleAgents, setVisibleAgents] = useState<TraitName[]>([]);
  const [doneAgents, setDoneAgents] = useState<Set<TraitName>>(new Set());
  const [activeAgents, setActiveAgents] = useState<Set<TraitName>>(new Set());
  const [synthVisible, setSynthVisible] = useState(false);
  const [synthesis, setSynthesis] = useState<string | null>(null);

  const timeoutsRef = useRef<ReturnType<typeof setTimeout>[]>([]);

  const clearAllTimeouts = () => {
    timeoutsRef.current.forEach((t) => clearTimeout(t));
    timeoutsRef.current = [];
  };

  const selectScenario = useCallback((id: string) => {
    clearAllTimeouts();
    setActiveScenarioId(id);
    setStatus("idle");
    setVisibleAgents([]);
    setDoneAgents(new Set());
    setActiveAgents(new Set());
    setSynthVisible(false);
    setSynthesis(null);
  }, []);

  const runCouncil = useCallback(() => {
    const scenario = scenarios.find((s) => s.id === activeScenarioId);
    if (!scenario) return;

    clearAllTimeouts();
    setStatus("running");
    setVisibleAgents([]);
    setDoneAgents(new Set());
    setActiveAgents(new Set());
    setSynthVisible(false);
    setSynthesis(scenario.synthesis);

    // Stagger agent reveals
    COUNCIL_AGENTS.forEach((agent, idx) => {
      const traitName = agent.traitName as TraitName;

      // Mark as active (typing) before it appears
      const activeTimeout = setTimeout(() => {
        setActiveAgents((prev) => new Set([...prev, traitName]));
        setVisibleAgents((prev) => {
          if (prev.includes(traitName)) return prev;
          return [...prev, traitName];
        });
      }, idx * AGENT_STAGGER_MS);

      timeoutsRef.current.push(activeTimeout);
    });

    // Show synthesis after all agents have had time to finish typing
    const lastAgentDelay = (COUNCIL_AGENTS.length - 1) * AGENT_STAGGER_MS;
    // Rough estimate: longest response ~600 chars * 12ms/char ≈ 7200ms
    const typingBudget = 7500;
    const synthTimeout = setTimeout(() => {
      setSynthVisible(true);
    }, lastAgentDelay + typingBudget + SYNTHESIS_DELAY_MS);

    // Mark complete after synthesis finishes typing
    const completionTimeout = setTimeout(() => {
      setStatus("complete");
      setActiveAgents(new Set());
    }, lastAgentDelay + typingBudget + SYNTHESIS_DELAY_MS + 5000);

    timeoutsRef.current.push(synthTimeout, completionTimeout);
  }, [activeScenarioId]);

  const markAgentDone = useCallback((traitName: TraitName) => {
    setDoneAgents((prev) => new Set([...prev, traitName]));
    setActiveAgents((prev) => {
      const next = new Set(prev);
      next.delete(traitName);
      return next;
    });

    // Check if all agents are done — if so, start synthesis earlier
    setDoneAgents((prev) => {
      const updated = new Set([...prev, traitName]);
      if (updated.size === COUNCIL_AGENTS.length) {
        clearAllTimeouts();
        const t1 = setTimeout(() => setSynthVisible(true), SYNTHESIS_DELAY_MS);
        const t2 = setTimeout(() => {
          setStatus("complete");
          setActiveAgents(new Set());
        }, SYNTHESIS_DELAY_MS + 5500);
        timeoutsRef.current.push(t1, t2);
      }
      return updated;
    });
  }, []);

  return [
    { status, activeScenarioId, visibleAgents, doneAgents, activeAgents, synthVisible, synthesis },
    { selectScenario, runCouncil, markAgentDone },
  ];
}
