import { COUNCIL_AGENTS } from "../agents/config";
import type { TraitName, CouncilStatus } from "../types";

interface AgentRosterProps {
  status: CouncilStatus;
  activeAgents: Set<TraitName>;
  doneAgents: Set<TraitName>;
}

export function AgentRoster({ status, activeAgents, doneAgents }: AgentRosterProps) {
  return (
    <div className="flex flex-col gap-2">
      <p className="text-xs font-mono text-gray-500 uppercase tracking-widest mb-1 px-1">
        Council
      </p>
      {COUNCIL_AGENTS.map((agent) => {
        const isActive = activeAgents.has(agent.traitName as TraitName);
        const isDone = doneAgents.has(agent.traitName as TraitName);
        const isIdle = !isActive && !isDone;

        return (
          <div
            key={agent.traitName}
            className={`flex items-center gap-2.5 px-3 py-2.5 rounded-lg border transition-all duration-300 ${
              isActive
                ? "border-opacity-60 bg-opacity-10"
                : isDone
                ? "border-gray-700 bg-gray-800/30"
                : "border-gray-800 bg-transparent"
            }`}
            style={
              isActive
                ? {
                    borderColor: agent.color + "99",
                    backgroundColor: agent.color + "11",
                  }
                : undefined
            }
          >
            {/* Colour dot */}
            <div
              className={`w-2 h-2 rounded-full flex-shrink-0 transition-all duration-300 ${
                isActive ? "animate-pulse-dot scale-125" : isDone ? "opacity-60" : "opacity-30"
              }`}
              style={{ backgroundColor: agent.color }}
            />

            {/* Name + role */}
            <div className="flex-1 min-w-0">
              <div
                className={`text-xs font-semibold transition-colors ${
                  isActive ? "" : isDone ? "text-gray-400" : "text-gray-600"
                }`}
                style={isActive ? { color: agent.color } : undefined}
              >
                {agent.name}
              </div>
              <div className="text-xs text-gray-600 truncate">{agent.traitName}</div>
            </div>

            {/* Status icon */}
            {isDone && (
              <svg
                className="w-3.5 h-3.5 text-gray-500 flex-shrink-0"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
                strokeWidth={2.5}
              >
                <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
              </svg>
            )}
            {isActive && (
              <span className="flex gap-0.5 flex-shrink-0">
                <span className="typing-dot" style={{ width: 4, height: 4 }} />
                <span className="typing-dot" style={{ width: 4, height: 4, animationDelay: "0.15s" }} />
                <span className="typing-dot" style={{ width: 4, height: 4, animationDelay: "0.3s" }} />
              </span>
            )}
          </div>
        );
      })}
    </div>
  );
}
