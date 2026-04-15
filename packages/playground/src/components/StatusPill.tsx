import type { CouncilStatus } from "../types";

interface StatusPillProps {
  status: CouncilStatus;
}

export function StatusPill({ status }: StatusPillProps) {
  const config = {
    idle: {
      label: "IDLE",
      dotClass: "bg-gray-500",
      pillClass: "bg-gray-800/80 text-gray-400 border-gray-700",
    },
    running: {
      label: "RUNNING",
      dotClass: "bg-emerald-400 animate-pulse-dot",
      pillClass: "bg-emerald-950/80 text-emerald-400 border-emerald-800/80",
    },
    complete: {
      label: "COMPLETE",
      dotClass: "bg-blue-400",
      pillClass: "bg-blue-950/80 text-blue-300 border-blue-800/80",
    },
  } as const;

  const { label, dotClass, pillClass } = config[status];

  return (
    <span
      className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-[11px] font-mono font-semibold border tracking-widest transition-all duration-300 ${pillClass}`}
    >
      <span className={`w-1.5 h-1.5 rounded-full ${dotClass}`} />
      {label}
    </span>
  );
}
