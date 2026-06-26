import { useEffect, useState } from "react";
import { AGENTS, TRAIT_NAMES } from "../agents/config";
import { MarkdownText } from "./MarkdownText";
import type { TraitName } from "../types";

interface AgentBubbleProps {
  traitName: TraitName;
  content: string;
  /** When true, animate the text appearing character by character */
  animate?: boolean;
  onDone?: () => void;
}

const TYPING_SPEED_MS = 10; // ms per character

export function AgentBubble({ traitName, content, animate = true, onDone }: AgentBubbleProps) {
  const agent = AGENTS[traitName];
  const [displayed, setDisplayed] = useState(animate ? "" : content);
  const [isDone, setIsDone] = useState(!animate);

  useEffect(() => {
    if (!animate) {
      setDisplayed(content);
      setIsDone(true);
      return;
    }

    setDisplayed("");
    setIsDone(false);
    let i = 0;
    const interval = setInterval(() => {
      i++;
      setDisplayed(content.slice(0, i));
      if (i >= content.length) {
        clearInterval(interval);
        setIsDone(true);
        onDone?.();
      }
    }, TYPING_SPEED_MS);

    return () => clearInterval(interval);
  }, [content, animate]);

  return (
    <div
      className="agent-bubble flex flex-col h-full rounded-xl border overflow-hidden bg-gray-900/30"
      style={{
        borderColor: agent.color + "33",
        boxShadow: isDone ? "none" : `0 0 20px ${agent.color}11`,
      }}
    >
      {/* Column header */}
      <div
        className="flex flex-col gap-1.5 px-3.5 py-3 border-b"
        style={{
          backgroundColor: agent.color + "12",
          borderColor: agent.color + "28",
        }}
      >
        {/* Top row: avatar + name + role badge + status */}
        <div className="flex items-center gap-2.5">
          <div
            className="w-8 h-8 rounded-lg flex items-center justify-center font-mono text-xs font-bold text-black shadow-md flex-shrink-0"
            style={{ backgroundColor: agent.color }}
          >
            {agent.symbol}
          </div>
          <div className="min-w-0 flex-1">
            <div className="flex items-center gap-2">
              <span className="font-semibold text-sm leading-tight" style={{ color: agent.color }}>
                {agent.name}
              </span>
              <span
                className="text-[10px] font-mono font-medium uppercase tracking-wider px-1.5 py-0.5 rounded-md"
                style={{
                  color: agent.color + "bb",
                  backgroundColor: agent.color + "15",
                }}
              >
                {traitName}
              </span>
            </div>
          </div>
          {/* Active indicator */}
          {!isDone && (
            <span className="ml-auto flex gap-0.5 flex-shrink-0">
              <span className="typing-dot" style={{ backgroundColor: agent.color }} />
              <span className="typing-dot" style={{ backgroundColor: agent.color, animationDelay: "0.15s" }} />
              <span className="typing-dot" style={{ backgroundColor: agent.color, animationDelay: "0.3s" }} />
            </span>
          )}
          {isDone && (
            <svg
              className="ml-auto w-4 h-4 flex-shrink-0"
              fill="none"
              viewBox="0 0 24 24"
              stroke={agent.color}
              strokeWidth={2}
              style={{ opacity: 0.6 }}
            >
              <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
            </svg>
          )}
        </div>
        {/* Bio line */}
        <p className="text-xs leading-snug italic" style={{ color: agent.color + "80" }}>
          {agent.bio}
        </p>

        {/* Trait intensity bars */}
        {agent.traits && (
          <div className="flex flex-col gap-1 mt-2">
            {TRAIT_NAMES.map((t) => {
              const value = agent.traits![t];
              const isPrimary = t === traitName;
              return (
                <div key={t} className="flex items-center gap-1.5">
                  <span
                    className="text-[9px] font-mono uppercase w-[52px] text-right flex-shrink-0"
                    style={{ color: isPrimary ? agent.color + "cc" : "#ffffff44" }}
                  >
                    {t.slice(0, 4)}
                  </span>
                  <div className="flex-1 h-1 rounded-full bg-white/5 overflow-hidden">
                    <div
                      className="h-full rounded-full transition-all duration-500"
                      style={{
                        width: `${value * 100}%`,
                        backgroundColor: isPrimary ? agent.color : "#ffffff33",
                      }}
                    />
                  </div>
                  <span
                    className="text-[9px] font-mono w-6 text-right flex-shrink-0"
                    style={{ color: isPrimary ? agent.color + "aa" : "#ffffff33" }}
                  >
                    {value.toFixed(1)}
                  </span>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Message body */}
      <div className="flex-1 px-3.5 py-3 text-sm text-gray-300 leading-relaxed overflow-y-auto">
        {displayed ? <MarkdownText>{displayed}</MarkdownText> : null}
        {!isDone && displayed.length === 0 && (
          <span className="inline-flex gap-0.5 align-middle">
            <span className="typing-dot" style={{ backgroundColor: agent.color }} />
            <span className="typing-dot" style={{ backgroundColor: agent.color, animationDelay: "0.15s" }} />
            <span className="typing-dot" style={{ backgroundColor: agent.color, animationDelay: "0.3s" }} />
          </span>
        )}
      </div>
    </div>
  );
}
