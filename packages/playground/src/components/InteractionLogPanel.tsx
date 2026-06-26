import { useEffect, useRef } from "react";
import { AGENTS } from "../agents/config";
import type { CouncilStatus, InteractionEntry } from "../types";

interface InteractionLogPanelProps {
  entries: InteractionEntry[];
  status: CouncilStatus;
}

const STEP_LABELS: Record<string, string> = {
  council_start: "Council started",
  node_enter: "Node entered",
  llm_request: "LLM request",
  llm_response: "LLM response",
  modifier: "Trait modifier",
  node_exit: "Node completed",
  node_error: "Error",
  subgraph: "Trait subgraph",
  council_complete: "Council complete",
};

function agentColor(entry: InteractionEntry): string {
  if (entry.agent === "Prism") return AGENTS.synthesis.color;
  const trait = entry.node.replace("agent_", "");
  const match = Object.values(AGENTS).find((a) => a.traitName === trait);
  return match?.color ?? "#a3a3a3";
}

function formatTime(timestamp: string): string {
  if (!timestamp) return "--:--:--";
  if (timestamp.length >= 19) return timestamp.slice(11, 19);
  return timestamp;
}

function EntryBody({ entry }: { entry: InteractionEntry }) {
  const data = entry.data ?? {};

  if (entry.step === "llm_request" && Array.isArray(data.messages)) {
    return (
      <div className="flex flex-col gap-2">
        {(data.messages as { role: string; content: string }[]).map((msg, i) => (
          <div key={i} className="rounded-lg bg-gray-950 border border-gray-600">
            <div className="px-2.5 py-1 text-[10px] font-mono uppercase tracking-wider text-violet-300 border-b border-gray-600 bg-gray-900">
              {msg.role}
            </div>
            <pre className="px-2.5 py-2 text-xs text-gray-100 whitespace-pre-wrap font-sans leading-relaxed max-h-64 overflow-y-auto">
              {msg.content || "(empty)"}
            </pre>
          </div>
        ))}
      </div>
    );
  }

  if (entry.step === "llm_response" && typeof data.content === "string") {
    return (
      <pre className="text-xs text-gray-100 whitespace-pre-wrap font-sans leading-relaxed bg-gray-950 border border-gray-600 rounded-lg px-2.5 py-2 max-h-64 overflow-y-auto">
        {data.content}
      </pre>
    );
  }

  return (
    <pre className="text-xs text-gray-200 whitespace-pre-wrap font-mono leading-relaxed bg-gray-950 border border-gray-600 rounded-lg px-2.5 py-2 overflow-x-auto max-h-64 overflow-y-auto">
      {JSON.stringify(data, null, 2)}
    </pre>
  );
}

export function InteractionLogPanel({ entries, status }: InteractionLogPanelProps) {
  const panelRef = useRef<HTMLDivElement>(null);
  const listRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (entries.length > 0 && panelRef.current) {
      panelRef.current.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }, [entries.length]);

  useEffect(() => {
    if (entries.length > 0 && listRef.current) {
      listRef.current.scrollTop = 0;
    }
  }, [entries.length]);

  if (status === "idle") return null;

  const isWaiting = entries.length === 0;

  return (
    <div
      ref={panelRef}
      className="flex-shrink-0 rounded-2xl border border-violet-400/60 bg-gray-800 shadow-lg shadow-black/40"
      data-testid="interaction-trace-panel"
    >
      <div className="px-4 py-3 border-b border-gray-600 bg-gray-900 flex items-center gap-3 rounded-t-2xl">
        <span className="text-xs font-mono font-bold uppercase tracking-wider text-violet-200">
          Interaction trace
        </span>
        {isWaiting ? (
          <span className="text-[11px] text-gray-300 font-mono flex items-center gap-1.5">
            <span className="inline-flex gap-0.5">
              <span className="typing-dot" />
              <span className="typing-dot" style={{ animationDelay: "0.15s" }} />
              <span className="typing-dot" style={{ animationDelay: "0.3s" }} />
            </span>
            Recording graph events…
          </span>
        ) : (
          <span className="text-[11px] text-violet-200 font-mono font-semibold">
            {entries.length} events
          </span>
        )}
      </div>

      {isWaiting ? (
        <div className="px-4 py-6 text-sm text-gray-300 text-center">
          Waiting for the council API — prompts, state snapshots, and LLM I/O will appear here.
        </div>
      ) : (
        <div
          ref={listRef}
          className="min-h-[8rem] max-h-[36rem] overflow-y-auto px-3 py-3 flex flex-col gap-3 rounded-b-2xl bg-gray-800"
        >
          {entries.map((entry, idx) => {
            const label = STEP_LABELS[entry.step] ?? entry.step;
            const color = agentColor(entry);

            return (
              <div
                key={`${entry.node}-${entry.step}-${entry.timestamp}-${idx}`}
                className="rounded-xl border border-gray-600 bg-gray-900"
              >
                <div className="flex items-center gap-2 px-3 py-2 border-b border-gray-600 bg-gray-800 flex-wrap">
                  <span
                    className="w-2.5 h-2.5 rounded-full flex-shrink-0 ring-1 ring-white/20"
                    style={{ backgroundColor: color }}
                  />
                  <span className="text-[11px] font-mono text-gray-400">{formatTime(entry.timestamp)}</span>
                  <span className="text-sm font-semibold text-white">{label}</span>
                  {typeof entry.data?.subgraph === "string" && (
                    <span className="text-[10px] font-mono text-violet-300/90">
                      [{entry.data.subgraph}]
                    </span>
                  )}
                  {entry.agent && (
                    <span
                      className="text-[11px] font-mono font-semibold px-1.5 py-0.5 rounded border"
                      style={{ color, borderColor: color + "66", backgroundColor: color + "22" }}
                    >
                      {entry.agent}
                    </span>
                  )}
                  <span className="text-[11px] font-mono text-gray-400 ml-auto">{entry.node}</span>
                </div>
                <div className="px-3 py-3">
                  <EntryBody entry={entry} />
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
