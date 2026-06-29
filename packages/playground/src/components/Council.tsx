import { COUNCIL_AGENTS } from "../agents/config";
import { AgentBubble } from "./AgentBubble";
import type { TraitName, CouncilStatus } from "../types";

interface CouncilProps {
  status: CouncilStatus;
  visibleAgents: TraitName[];
  doneAgents: Set<TraitName>;
  responses: Partial<Record<TraitName, string>>;
  onAgentDone: (traitName: TraitName) => void;
}

export function Council({
  status,
  visibleAgents,
  doneAgents,
  responses,
  onAgentDone,
}: CouncilProps) {
  const hasResponses = Object.keys(responses).length > 0;

  if (status === "idle" || !hasResponses) {
    return (
      <div className="flex items-center justify-center min-h-[12rem] py-8">
        <div className="text-center max-w-md mx-auto px-4">
          <div className="flex items-center justify-center gap-3 mb-6">
            {COUNCIL_AGENTS.map((agent, idx) => (
              <div
                key={agent.traitName}
                className="scale-in"
                style={{ animationDelay: `${idx * 0.08}s` }}
              >
                <div
                  className="w-10 h-10 rounded-xl flex items-center justify-center font-mono text-xs font-bold text-black shadow-lg"
                  style={{ backgroundColor: agent.color }}
                  title={`${agent.name} — ${agent.traitName}`}
                >
                  {agent.symbol}
                </div>
              </div>
            ))}
          </div>
          <h2 className="text-lg font-semibold text-gray-200 mb-2">Council Awaiting</h2>
          <p className="text-sm text-gray-500 leading-relaxed">
            Describe a decision above and convene the council. Five agents deliberate in parallel,
            then Prism synthesizes a verdict.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-3 w-full max-w-3xl mx-auto">
      {COUNCIL_AGENTS.map((agent, idx) => {
        const traitName = agent.traitName as TraitName;
        const isVisible = visibleAgents.includes(traitName);

        if (!isVisible) return null;

        return (
          <div key={traitName} className="fade-in" style={{ animationDelay: `${idx * 0.05}s` }}>
            <AgentBubble
              traitName={traitName}
              content={responses[traitName] ?? ""}
              animate={!doneAgents.has(traitName)}
              onDone={() => onAgentDone(traitName)}
            />
          </div>
        );
      })}
    </div>
  );
}
