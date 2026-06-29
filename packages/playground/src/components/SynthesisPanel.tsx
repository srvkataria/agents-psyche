import { useEffect, useState } from "react";
import { AGENTS } from "../agents/config";
import { BulletMarkdown } from "./BulletMarkdown";
import { toBulletItems } from "../lib/formatBullets";

interface SynthesisPanelProps {
  synthesis: string | null;
  visible: boolean;
}

export function SynthesisPanel({ synthesis, visible }: SynthesisPanelProps) {
  const prism = AGENTS.synthesis;
  const allItems = synthesis ? toBulletItems(synthesis) : [];
  const [visibleCount, setVisibleCount] = useState(0);
  const isDone = visibleCount >= allItems.length && allItems.length > 0;

  useEffect(() => {
    if (!synthesis || !visible) {
      setVisibleCount(0);
      return;
    }

    const items = toBulletItems(synthesis);
    setVisibleCount(0);
    if (items.length === 0) return;

    let count = 0;
    const stepMs = Math.min(700, Math.max(300, 1000 / items.length));
    const interval = setInterval(() => {
      count += 1;
      setVisibleCount(count);
      if (count >= items.length) clearInterval(interval);
    }, stepMs);

    return () => clearInterval(interval);
  }, [synthesis, visible]);

  if (!visible) return null;

  const visibleItems = allItems.slice(0, visibleCount);

  return (
    <div className="w-full max-w-3xl mx-auto">
      <div
        className="synthesis-glow fade-in rounded-2xl border p-5"
        style={{
          backgroundColor: prism.color + "0c",
          borderColor: prism.color + "35",
        }}
      >
        <div className="flex items-center gap-3 mb-4">
          <div
            className="w-9 h-9 rounded-lg flex items-center justify-center font-mono text-xs font-bold text-black shadow-lg"
            style={{ backgroundColor: prism.color }}
          >
            {prism.symbol}
          </div>
          <div className="flex items-center gap-2 flex-wrap">
            <span className="font-bold text-base" style={{ color: prism.color }}>
              {prism.name}
            </span>
            <span className="text-xs text-gray-500 font-mono uppercase tracking-wide">
              synthesis
            </span>
          </div>
          <div className="ml-auto flex items-center gap-2">
            {isDone && (
              <svg
                className="w-4 h-4"
                fill="none"
                viewBox="0 0 24 24"
                stroke={prism.color}
                strokeWidth={2}
                style={{ opacity: 0.6 }}
              >
                <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
              </svg>
            )}
            <span
              className="text-xs font-mono font-bold px-2.5 py-1 rounded-lg border tracking-wider"
              style={{
                color: prism.color,
                borderColor: prism.color + "44",
                backgroundColor: prism.color + "18",
              }}
            >
              VERDICT
            </span>
          </div>
        </div>

        <div
          className="h-px mb-4"
          style={{ backgroundColor: prism.color + "25" }}
        />

        {visibleCount > 0 ? (
          <BulletMarkdown
            items={visibleItems}
            bulletClassName="text-sm text-gray-100"
          />
        ) : (
          <span className="inline-flex gap-0.5">
            <span className="typing-dot" style={{ backgroundColor: prism.color }} />
            <span className="typing-dot" style={{ backgroundColor: prism.color, animationDelay: "0.15s" }} />
            <span className="typing-dot" style={{ backgroundColor: prism.color, animationDelay: "0.3s" }} />
          </span>
        )}
      </div>
    </div>
  );
}
