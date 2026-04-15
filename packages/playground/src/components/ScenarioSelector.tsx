import { scenarios } from "../agents/scenarios";
import type { CouncilStatus } from "../types";

interface ScenarioSelectorProps {
  activeId: string;
  status: CouncilStatus;
  onSelect: (id: string) => void;
  onRun: () => void;
}

export function ScenarioSelector({ activeId, status, onSelect, onRun }: ScenarioSelectorProps) {
  const isRunning = status === "running";
  const activeScenario = scenarios.find((s) => s.id === activeId);

  return (
    <div className="flex flex-col gap-4">
      {/* Scenario pills row */}
      <div className="flex items-center gap-2 flex-wrap">
        <span className="text-xs text-gray-500 font-medium uppercase tracking-wider mr-1">
          Scenario
        </span>
        {scenarios.map((s) => (
          <button
            key={s.id}
            onClick={() => !isRunning && onSelect(s.id)}
            disabled={isRunning}
            className={`scenario-pill px-3.5 py-1.5 rounded-lg text-xs font-mono font-semibold border tracking-wider ${
              s.id === activeId
                ? "bg-violet-900/60 border-violet-500/70 text-violet-300 shadow-sm shadow-violet-900/40"
                : "bg-gray-800/60 border-gray-700/80 text-gray-400 hover:border-gray-500 hover:text-gray-200 hover:bg-gray-800"
            } disabled:opacity-40 disabled:cursor-not-allowed disabled:hover:transform-none`}
          >
            {s.label}
          </button>
        ))}
      </div>

      {/* Active scenario question + run button */}
      {activeScenario && (
        <div className="flex items-center gap-4 flex-wrap sm:flex-nowrap">
          <div className="flex-1 min-w-0">
            <p className="text-base font-medium text-white leading-snug">
              {activeScenario.title}
            </p>
          </div>
          <button
            onClick={onRun}
            disabled={isRunning}
            className={`btn-shimmer flex-shrink-0 flex items-center gap-2.5 px-5 py-2.5 rounded-xl text-sm font-semibold transition-all duration-200 ${
              isRunning
                ? "bg-gray-800 text-gray-500 cursor-not-allowed border border-gray-700"
                : "bg-violet-600 hover:bg-violet-500 text-white border border-violet-500/50 shadow-lg shadow-violet-900/40 hover:shadow-violet-800/60 hover:scale-[1.02] active:scale-[0.98]"
            }`}
          >
            {isRunning ? (
              <>
                <span className="flex gap-0.5">
                  <span className="typing-dot" />
                  <span className="typing-dot" style={{ animationDelay: "0.15s" }} />
                  <span className="typing-dot" style={{ animationDelay: "0.3s" }} />
                </span>
                Deliberating...
              </>
            ) : (
              <>
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M5 3l14 9-14 9V3z" />
                </svg>
                Convene Council
              </>
            )}
          </button>
        </div>
      )}
    </div>
  );
}
