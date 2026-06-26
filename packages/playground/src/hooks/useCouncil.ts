/**
 * useCouncil — orchestrates live council deliberation in the playground.
 * Calls the Psyche API server, which forwards to Claude via the Council.
 */

import { useState, useCallback, useRef } from "react";
import { COUNCIL_AGENTS } from "../agents/config";
import type { TraitName, CouncilStatus, InteractionEntry } from "../types";
import { normalizeInteractionLog } from "../lib/interactionLog";

/** How long to wait before showing each agent's response (ms). */
const AGENT_STAGGER_MS = 600;

/** How long after all agents to show Prism synthesis (ms). */
const SYNTHESIS_DELAY_MS = 800;

export interface CouncilHookState {
  status: CouncilStatus;
  visibleAgents: TraitName[];
  doneAgents: Set<TraitName>;
  synthVisible: boolean;
  synthesis: string | null;
  activeAgents: Set<TraitName>;
  question: string;
  responses: Partial<Record<TraitName, string>>;
  interactionLog: InteractionEntry[];
  error: string | null;
}

export interface CouncilHookActions {
  runCouncil: () => void;
  markAgentDone: (traitName: TraitName) => void;
  setQuestion: (q: string) => void;
}

export function useCouncil(): [CouncilHookState, CouncilHookActions] {
  const [status, setStatus] = useState<CouncilStatus>("idle");
  const [visibleAgents, setVisibleAgents] = useState<TraitName[]>([]);
  const [doneAgents, setDoneAgents] = useState<Set<TraitName>>(new Set());
  const [activeAgents, setActiveAgents] = useState<Set<TraitName>>(new Set());
  const [synthVisible, setSynthVisible] = useState(false);
  const [synthesis, setSynthesis] = useState<string | null>(null);
  const [question, setQuestion] = useState("");
  const [responses, setResponses] = useState<Partial<Record<TraitName, string>>>({});
  const [interactionLog, setInteractionLog] = useState<InteractionEntry[]>([]);
  const [error, setError] = useState<string | null>(null);

  const timeoutsRef = useRef<ReturnType<typeof setTimeout>[]>([]);

  const clearAllTimeouts = () => {
    timeoutsRef.current.forEach((t) => clearTimeout(t));
    timeoutsRef.current = [];
  };

  const runCouncil = useCallback(async () => {
    const trimmed = question.trim();
    if (!trimmed) return;

    clearAllTimeouts();
    setStatus("running");
    setVisibleAgents([]);
    setDoneAgents(new Set());
    setActiveAgents(new Set());
    setSynthVisible(false);
    setSynthesis(null);
    setResponses({});
    setInteractionLog([]);
    setError(null);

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
        body: JSON.stringify({ question: trimmed }),
      });

      if (!res.ok) {
        const body = await res.json().catch(() => ({ detail: res.statusText }));
        throw new Error(body.detail || `API error ${res.status}`);
      }

      const data = await res.json();

      // Set trace first so the panel populates even if agent mapping fails
      const trace = normalizeInteractionLog(data.interaction_log ?? data.interactionLog);
      setInteractionLog(trace);

      const mapped: Partial<Record<TraitName, string>> = {};
      for (const agent of data.agents ?? []) {
        if (agent.response) {
          mapped[agent.trait as TraitName] = agent.response;
        }
      }

      setResponses(mapped);
      setSynthesis(data.synthesis ?? null);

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
  }, [question]);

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
      visibleAgents,
      doneAgents,
      activeAgents,
      synthVisible,
      synthesis,
      question,
      responses,
      interactionLog,
      error,
    },
    { runCouncil, markAgentDone, setQuestion },
  ];
}
