/**
 * useCouncil — orchestrates the council simulation for the playground.
 *
 * In mock mode (default): staggered reveal of pre-written scenario responses.
 * In live mode (VITE_USE_LIVE_API=true): calls the Psyche API server which
 * forwards to Claude via the Council.
 */

import { useState, useCallback, useRef } from "react";
import { COUNCIL_AGENTS } from "../agents/config";
import { scenarios } from "../agents/scenarios";
import type { TraitName, CouncilStatus } from "../types";

const IS_LIVE = import.meta.env.VITE_USE_LIVE_API === "true";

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
  isLive: boolean;
  customQuestion: string;
  liveResponses: Partial<Record<TraitName, string>>;
  error: string | null;
}

export interface CouncilHookActions {
  selectScenario: (id: string) => void;
  runCouncil: () => void;
  markAgentDone: (traitName: TraitName) => void;
  setCustomQuestion: (q: string) => void;
}

export function useCouncil(): [CouncilHookState, CouncilHookActions] {
  const [status, setStatus] = useState<CouncilStatus>("idle");
  const [activeScenarioId, setActiveScenarioId] = useState<string>(scenarios[0]?.id ?? "");
  const [visibleAgents, setVisibleAgents] = useState<TraitName[]>([]);
  const [doneAgents, setDoneAgents] = useState<Set<TraitName>>(new Set());
  const [activeAgents, setActiveAgents] = useState<Set<TraitName>>(new Set());
  const [synthVisible, setSynthVisible] = useState(false);
  const [synthesis, setSynthesis] = useState<string | null>(null);
  const [customQuestion, setCustomQuestion] = useState("");
  const [liveResponses, setLiveResponses] = useState<Partial<Record<TraitName, string>>>({});
  const [error, setError] = useState<string | null>(null);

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
    setLiveResponses({});
    setError(null);
  }, []);

  // -----------------------------------------------------------------------
  // Mock mode — staggered reveal of pre-written responses
  // -----------------------------------------------------------------------

  const runMock = useCallback(() => {
    const scenario = scenarios.find((s) => s.id === activeScenarioId);
    if (!scenario) return;

    clearAllTimeouts();
    setStatus("running");
    setVisibleAgents([]);
    setDoneAgents(new Set());
    setActiveAgents(new Set());
    setSynthVisible(false);
    setSynthesis(scenario.synthesis);
    setLiveResponses({});
    setError(null);

    COUNCIL_AGENTS.forEach((agent, idx) => {
      const traitName = agent.traitName as TraitName;
      const activeTimeout = setTimeout(() => {
        setActiveAgents((prev) => new Set([...prev, traitName]));
        setVisibleAgents((prev) => {
          if (prev.includes(traitName)) return prev;
          return [...prev, traitName];
        });
      }, idx * AGENT_STAGGER_MS);
      timeoutsRef.current.push(activeTimeout);
    });

    const lastAgentDelay = (COUNCIL_AGENTS.length - 1) * AGENT_STAGGER_MS;
    const typingBudget = 7500;
    const synthTimeout = setTimeout(() => {
      setSynthVisible(true);
    }, lastAgentDelay + typingBudget + SYNTHESIS_DELAY_MS);

    const completionTimeout = setTimeout(() => {
      setStatus("complete");
      setActiveAgents(new Set());
    }, lastAgentDelay + typingBudget + SYNTHESIS_DELAY_MS + 5000);

    timeoutsRef.current.push(synthTimeout, completionTimeout);
  }, [activeScenarioId]);

  // -----------------------------------------------------------------------
  // Live mode — call the Psyche API server
  // -----------------------------------------------------------------------

  const runLive = useCallback(async () => {
    const question = customQuestion.trim();
    if (!question) return;

    clearAllTimeouts();
    setStatus("running");
    setVisibleAgents([]);
    setDoneAgents(new Set());
    setActiveAgents(new Set());
    setSynthVisible(false);
    setSynthesis(null);
    setLiveResponses({});
    setError(null);

    // Show all agents as "active/typing" immediately
    COUNCIL_AGENTS.forEach((agent, idx) => {
      const traitName = agent.traitName as TraitName;
      const t = setTimeout(() => {
        setActiveAgents((prev) => new Set([...prev, traitName]));
        setVisibleAgents((prev) => {
          if (prev.includes(traitName)) return prev;
          return [...prev, traitName];
        });
      }, idx * 200);
      timeoutsRef.current.push(t);
    });

    try {
      const res = await fetch("/api/council", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question }),
      });

      if (!res.ok) {
        const body = await res.json().catch(() => ({ detail: res.statusText }));
        throw new Error(body.detail || `API error ${res.status}`);
      }

      const data = await res.json();

      // Map API response to trait-keyed responses
      const responses: Partial<Record<TraitName, string>> = {};
      for (const agent of data.agents) {
        if (agent.response) {
          responses[agent.trait as TraitName] = agent.response;
        }
      }

      setLiveResponses(responses);
      setSynthesis(data.synthesis);

      // Reveal agents with stagger
      setVisibleAgents([]);
      setDoneAgents(new Set());
      setActiveAgents(new Set());

      COUNCIL_AGENTS.forEach((agent, idx) => {
        const traitName = agent.traitName as TraitName;
        const t = setTimeout(() => {
          setActiveAgents((prev) => new Set([...prev, traitName]));
          setVisibleAgents((prev) => {
            if (prev.includes(traitName)) return prev;
            return [...prev, traitName];
          });
        }, idx * AGENT_STAGGER_MS);
        timeoutsRef.current.push(t);
      });

    } catch (err) {
      setError(err instanceof Error ? err.message : "Unknown error");
      setStatus("idle");
      setActiveAgents(new Set());
    }
  }, [customQuestion]);

  // -----------------------------------------------------------------------

  const runCouncil = useCallback(() => {
    if (IS_LIVE) {
      runLive();
    } else {
      runMock();
    }
  }, [runLive, runMock]);

  const markAgentDone = useCallback((traitName: TraitName) => {
    setDoneAgents((prev) => new Set([...prev, traitName]));
    setActiveAgents((prev) => {
      const next = new Set(prev);
      next.delete(traitName);
      return next;
    });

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
    {
      status,
      activeScenarioId,
      visibleAgents,
      doneAgents,
      activeAgents,
      synthVisible,
      synthesis,
      isLive: IS_LIVE,
      customQuestion,
      liveResponses,
      error,
    },
    { selectScenario, runCouncil, markAgentDone, setCustomQuestion },
  ];
}
