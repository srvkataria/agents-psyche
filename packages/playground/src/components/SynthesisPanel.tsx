import { useEffect, useState } from "react";
import { AGENTS } from "../agents/config";
import { MarkdownText } from "./MarkdownText";

interface SynthesisPanelProps {
  synthesis: string | null;
  visible: boolean;
}

const TYPING_SPEED_MS = 10;

export function SynthesisPanel({ synthesis, visible }: SynthesisPanelProps) {
  const prism = AGENTS.synthesis;
  const [displayed, setDisplayed] = useState("");
  const [isDone, setIsDone] = useState(false);

  useEffect(() => {
    if (!synthesis || !visible) {
      setDisplayed("");
      setIsDone(false);
      return;
    }

    setDisplayed("");
    setIsDone(false);
    let i = 0;
    const interval = setInterval(() => {
      i++;
      setDisplayed(synthesis.slice(0, i));
      if (i >= synthesis.length) {
        clearInterval(interval);
        setIsDone(true);
      }
    }, TYPING_SPEED_MS);

    return () => clearInterval(interval);
  }, [synthesis, visible]);

  if (!visible) return null;

  return (
    <div className="flex justify-center">
      <div
        className="synthesis-glow fade-in rounded-2xl p-5 w-full max-w-3xl"
        style={{
          backgroundColor: prism.color + "0a",
        }}
      >
        {/* Header row */}
        <div className="flex items-center gap-3 mb-4">
          <div
            className="w-9 h-9 rounded-lg flex items-center justify-center font-mono text-xs font-bold text-black shadow-lg"
            style={{ backgroundColor: prism.color }}
          >
            {prism.symbol}
          </div>
          <div className="flex items-center gap-2">
            <span className="font-semibold text-sm" style={{ color: prism.color }}>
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
              className="text-xs font-mono font-semibold px-2.5 py-1 rounded-lg border tracking-wider"
              style={{
                color: prism.color,
                borderColor: prism.color + "33",
                backgroundColor: prism.color + "12",
              }}
            >
              VERDICT
            </span>
          </div>
        </div>

        {/* Divider */}
        <div
          className="h-px mb-4"
          style={{ backgroundColor: prism.color + "20" }}
        />

        {/* Verdict text */}
        <div className="text-sm text-gray-200 leading-relaxed">
          {displayed ? <MarkdownText>{displayed}</MarkdownText> : null}
          {!isDone && (
            <span className="inline-flex gap-0.5 ml-1 align-middle">
              <span className="typing-dot" style={{ backgroundColor: prism.color }} />
              <span className="typing-dot" style={{ backgroundColor: prism.color, animationDelay: "0.15s" }} />
              <span className="typing-dot" style={{ backgroundColor: prism.color, animationDelay: "0.3s" }} />
            </span>
          )}
        </div>
      </div>
    </div>
  );
}
