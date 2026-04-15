import { scenarios } from "./agents/scenarios";
import { COUNCIL_AGENTS } from "./agents/config";
import { Council } from "./components/Council";
import { ScenarioSelector } from "./components/ScenarioSelector";
import { SynthesisPanel } from "./components/SynthesisPanel";
import { StatusPill } from "./components/StatusPill";
import { useCouncil } from "./hooks/useCouncil";
import type { TraitName } from "./types";

export default function App() {
  const [state, actions] = useCouncil();
  const {
    status,
    activeScenarioId,
    visibleAgents,
    doneAgents,
    synthVisible,
    synthesis,
    isLive,
    customQuestion,
    liveResponses,
    error,
  } = state;
  const { selectScenario, runCouncil, markAgentDone, setCustomQuestion } = actions;

  const activeScenario = scenarios.find((s) => s.id === activeScenarioId) ?? null;
  const totalAgents = COUNCIL_AGENTS.length;
  const progressPercent = status === "idle" ? 0 : status === "complete" ? 100 : Math.round((doneAgents.size / totalAgents) * 90);

  return (
    <div className="min-h-screen bg-gray-950 text-white flex flex-col">
      {/* ------------------------------------------------------------------ */}
      {/* Header                                                              */}
      {/* ------------------------------------------------------------------ */}
      <header className="border-b border-gray-800/60 px-4 sm:px-6 py-3.5 flex items-center gap-4 bg-gray-950/95 backdrop-blur-md sticky top-0 z-10">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-violet-600/80 border border-violet-500/40 flex items-center justify-center shadow-sm shadow-violet-900/30">
            <svg className="w-4 h-4 text-violet-200" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M9.813 15.904L9 18.75l-.813-2.846a4.5 4.5 0 00-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 003.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 003.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 00-3.09 3.09z" />
            </svg>
          </div>
          <div className="flex items-baseline gap-2">
            <span className="font-bold text-white text-sm tracking-tight">Psyche</span>
            <span className="hidden sm:inline text-xs text-gray-500 font-mono">Multi-Agent Council</span>
          </div>
        </div>

        <div className="ml-auto flex items-center gap-3">
          {isLive && (
            <span className="text-[10px] font-mono font-semibold px-2 py-1 rounded-md bg-emerald-900/40 text-emerald-400 border border-emerald-700/40">
              LIVE API
            </span>
          )}
          <StatusPill status={status} />
          <a
            href="https://github.com/srvkataria/agents-psyche"
            target="_blank"
            rel="noopener noreferrer"
            className="text-gray-600 hover:text-gray-300 transition-colors p-1 rounded-lg hover:bg-gray-800/50"
          >
            <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 24 24">
              <path fillRule="evenodd" clipRule="evenodd" d="M12 2C6.477 2 2 6.484 2 12.017c0 4.425 2.865 8.18 6.839 9.504.5.092.682-.217.682-.483 0-.237-.008-.868-.013-1.703-2.782.605-3.369-1.343-3.369-1.343-.454-1.158-1.11-1.466-1.11-1.466-.908-.62.069-.608.069-.608 1.003.07 1.531 1.032 1.531 1.032.892 1.53 2.341 1.088 2.91.832.092-.647.35-1.088.636-1.338-2.22-.253-4.555-1.113-4.555-4.951 0-1.093.39-1.988 1.029-2.688-.103-.253-.446-1.272.098-2.65 0 0 .84-.27 2.75 1.026A9.564 9.564 0 0112 6.844c.85.004 1.705.115 2.504.337 1.909-1.296 2.747-1.027 2.747-1.027.546 1.379.202 2.398.1 2.651.64.7 1.028 1.595 1.028 2.688 0 3.848-2.339 4.695-4.566 4.943.359.309.678.92.678 1.855 0 1.338-.012 2.419-.012 2.747 0 .268.18.58.688.482A10.019 10.019 0 0022 12.017C22 6.484 17.522 2 12 2z" />
            </svg>
          </a>
        </div>
      </header>

      {/* ------------------------------------------------------------------ */}
      {/* Scenario bar / Question input                                       */}
      {/* ------------------------------------------------------------------ */}
      <div className="border-b border-gray-800/40 px-4 sm:px-6 py-4 bg-gray-900/30">
        {isLive ? (
          <div className="flex flex-col gap-3">
            <div className="flex items-center gap-2">
              <span className="text-xs text-gray-500 font-medium uppercase tracking-wider">
                Ask the Council
              </span>
            </div>
            <div className="flex items-start gap-3 flex-wrap sm:flex-nowrap">
              <textarea
                value={customQuestion}
                onChange={(e) => setCustomQuestion(e.target.value)}
                placeholder="Describe a decision you need help with..."
                disabled={status === "running"}
                rows={2}
                className="flex-1 min-w-0 bg-gray-800/60 border border-gray-700/80 rounded-xl px-4 py-3 text-sm text-white placeholder-gray-500 focus:outline-none focus:border-violet-500/60 focus:ring-1 focus:ring-violet-500/30 resize-none disabled:opacity-40"
              />
              <button
                onClick={runCouncil}
                disabled={status === "running" || !customQuestion.trim()}
                className={`flex-shrink-0 flex items-center gap-2.5 px-5 py-3 rounded-xl text-sm font-semibold transition-all duration-200 ${
                  status === "running" || !customQuestion.trim()
                    ? "bg-gray-800 text-gray-500 cursor-not-allowed border border-gray-700"
                    : "bg-violet-600 hover:bg-violet-500 text-white border border-violet-500/50 shadow-lg shadow-violet-900/40 hover:shadow-violet-800/60 hover:scale-[1.02] active:scale-[0.98]"
                }`}
              >
                {status === "running" ? (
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
            {error && (
              <p className="text-xs text-red-400 bg-red-900/20 border border-red-800/40 rounded-lg px-3 py-2">
                {error}
              </p>
            )}
          </div>
        ) : (
          <ScenarioSelector
            activeId={activeScenarioId}
            status={status}
            onSelect={selectScenario}
            onRun={runCouncil}
          />
        )}
      </div>

      {/* ------------------------------------------------------------------ */}
      {/* Council arena                                                       */}
      {/* ------------------------------------------------------------------ */}
      <main className="flex-1 flex flex-col min-w-0 overflow-y-auto">
        <div className="flex-1 px-4 sm:px-6 py-6 flex flex-col gap-5 w-full">
          <Council
            scenario={isLive ? null : activeScenario}
            status={status}
            visibleAgents={visibleAgents}
            doneAgents={doneAgents}
            onAgentDone={(t: TraitName) => markAgentDone(t)}
            liveResponses={isLive ? liveResponses : undefined}
          />

          <SynthesisPanel synthesis={synthesis} visible={synthVisible} />
          <div className="h-2" />
        </div>
      </main>

      {/* ------------------------------------------------------------------ */}
      {/* Footer with progress bar                                            */}
      {/* ------------------------------------------------------------------ */}
      <footer className="border-t border-gray-800/40 bg-gray-950">
        {status !== "idle" && (
          <div className="h-0.5 bg-gray-800/60">
            <div
              className="progress-bar h-full rounded-r-full"
              style={{
                width: `${progressPercent}%`,
                background: status === "complete"
                  ? "linear-gradient(90deg, #6d28d9, #3b82f6)"
                  : "linear-gradient(90deg, #7c3aed, #a78bfa)",
              }}
            />
          </div>
        )}
        <div className="px-4 sm:px-6 py-3 flex items-center justify-between text-xs text-gray-600">
          <span className="flex items-center gap-2">
            <span className="font-medium">Psyche</span>
            <span className="text-gray-700">·</span>
            <span className="text-gray-700">{isLive ? "Live mode" : "Mock mode"}</span>
          </span>
          <span className="font-mono flex items-center gap-1.5">
            <span
              className="inline-flex items-center gap-1"
              style={{ color: doneAgents.size > 0 ? "#a78bfa" : undefined }}
            >
              {doneAgents.size}/{totalAgents}
            </span>
            <span className="text-gray-700">agents done</span>
          </span>
        </div>
      </footer>
    </div>
  );
}
