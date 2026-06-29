import { useEffect, useState } from "react";
import { AGENTS } from "../agents/config";
import { BulletMarkdown } from "./BulletMarkdown";
import { toBulletItems } from "../lib/formatBullets";
import type { TraitName } from "../types";

interface AgentBubbleProps {
  traitName: TraitName;
  content: string;
  animate?: boolean;
  onDone?: () => void;
}

export function AgentBubble({ traitName, content, animate = true, onDone }: AgentBubbleProps) {
  const agent = AGENTS[traitName];
  const allItems = toBulletItems(content);
  const [visibleCount, setVisibleCount] = useState(animate ? 0 : allItems.length);

  const isDone = !animate || visibleCount >= allItems.length;

  useEffect(() => {
    if (!animate) {
      setVisibleCount(allItems.length);
      return;
    }

    setVisibleCount(0);
    if (allItems.length === 0) {
      onDone?.();
      return;
    }

    let count = 0;
    const stepMs = Math.min(800, Math.max(350, 1200 / allItems.length));
    const interval = setInterval(() => {
      count += 1;
      setVisibleCount(count);
      if (count >= allItems.length) {
        clearInterval(interval);
        onDone?.();
      }
    }, stepMs);

    return () => clearInterval(interval);
    // eslint-disable-next-line react-hooks/exhaustive-deps -- onDone stable enough per run
  }, [content, animate, allItems.length]);

  const visibleItems = allItems.slice(0, visibleCount);

  return (
    <div
      className="rounded-xl border overflow-hidden bg-gray-900/40"
      style={{
        borderColor: agent.color + "40",
        boxShadow: isDone ? "none" : `0 0 16px ${agent.color}12`,
      }}
    >
      <div
        className="flex items-center gap-2.5 px-4 py-2.5 border-b"
        style={{
          backgroundColor: agent.color + "14",
          borderColor: agent.color + "28",
        }}
      >
        <div
          className="w-7 h-7 rounded-lg flex items-center justify-center font-mono text-[10px] font-bold text-black flex-shrink-0"
          style={{ backgroundColor: agent.color }}
        >
          {agent.symbol}
        </div>
        <div className="min-w-0 flex-1 flex items-center gap-2 flex-wrap">
          <span className="font-bold text-sm" style={{ color: agent.color }}>
            {agent.name}
          </span>
          <span
            className="text-[10px] font-mono font-semibold uppercase tracking-wider px-1.5 py-0.5 rounded"
            style={{ color: agent.color, backgroundColor: agent.color + "20" }}
          >
            {traitName}
          </span>
        </div>
        {!isDone && (
          <span className="flex gap-0.5 flex-shrink-0">
            <span className="typing-dot" style={{ backgroundColor: agent.color }} />
            <span className="typing-dot" style={{ backgroundColor: agent.color, animationDelay: "0.15s" }} />
          </span>
        )}
        {isDone && allItems.length > 0 && (
          <svg
            className="w-4 h-4 flex-shrink-0"
            fill="none"
            viewBox="0 0 24 24"
            stroke={agent.color}
            strokeWidth={2}
            style={{ opacity: 0.7 }}
          >
            <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
          </svg>
        )}
      </div>

      <div className="px-4 py-3">
        {visibleCount > 0 ? (
          <BulletMarkdown items={visibleItems} />
        ) : (
          <span className="inline-flex gap-0.5">
            <span className="typing-dot" style={{ backgroundColor: agent.color }} />
            <span className="typing-dot" style={{ backgroundColor: agent.color, animationDelay: "0.15s" }} />
            <span className="typing-dot" style={{ backgroundColor: agent.color, animationDelay: "0.3s" }} />
          </span>
        )}
      </div>
    </div>
  );
}
