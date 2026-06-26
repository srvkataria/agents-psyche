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
      <div className="flex items-center justify-center min-h-[16rem] py-8">
        <div className="text-center max-w-md mx-auto px-4">
          <div className="flex items-center justify-center gap-3 mb-6">
            {COUNCIL_AGENTS.map((agent, idx) => (
              <div
                key={agent.traitName}
                className="scale-in"
                style={{ animationDelay: `${idx * 0.08}s` }}
              >
                <div
                  className="w-10 h-10 rounded-xl flex items-center justify-center font-mono text-xs font-bold text-black shadow-lg transition-transform hover:scale-110 cursor-default"
                  style={{ backgroundColor: agent.color }}
                  title={`${agent.name} — ${agent.traitName}`}
                >
                  {agent.symbol}
                </div>
              </div>
            ))}
          </div>

          <div className="float-gentle">
            <h2 className="text-lg font-semibold text-gray-200 mb-2">
              Council Awaiting
            </h2>
            <p className="text-sm text-gray-500 leading-relaxed">
              Describe a decision above and convene the council. Five personality agents will
              deliberate from their unique perspectives, then Prism will synthesize a verdict.
            </p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div
      className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5 gap-4"
      style={{ minHeight: "20rem" }}
    >
      {COUNCIL_AGENTS.map((agent, idx) => {
        const traitName = agent.traitName as TraitName;
        const isVisible = visibleAgents.includes(traitName);

        return (
          <div
            key={traitName}
            className={`flex flex-col transition-opacity duration-300 ${
              isVisible ? "fade-in opacity-100" : "opacity-0 pointer-events-none"
            }`}
            style={{ animationDelay: `${idx * 0.05}s`, minHeight: "20rem" }}
          >
            {isVisible && (
              <AgentBubble
                traitName={traitName}
                content={responses[traitName] ?? ""}
                animate={!doneAgents.has(traitName)}
                onDone={() => onAgentDone(traitName)}
              />
            )}
          </div>
        );
      })}
    </div>
  );
}
