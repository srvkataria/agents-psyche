/**
 * Split agent/synthesis prose into crisp bullet lines for display.
 */

const BULLET_PREFIX = /^[-•*]\s+/;
const SENTENCE_SPLIT = /(?<=[.!?])\s+(?=[A-Z*[])/;

/** Prefixes that should render bold (blocked, escalated, etc.) */
export function highlightBulletText(line: string): string {
  const trimmed = line.trim();
  if (!trimmed) return trimmed;

  // Already has markdown bold
  if (trimmed.includes("**")) return trimmed;

  // Bracketed status lines: [Veil — deliberation blocked] ...
  const bracketMatch = trimmed.match(/^(\[[^\]]+\])\s*(.*)$/);
  if (bracketMatch) {
    const rest = bracketMatch[2];
    return `**${bracketMatch[1]}**${rest ? ` ${rest}` : ""}`;
  }

  // Lead with strong verbs / labels before colon
  const colonMatch = trimmed.match(/^([A-Za-z][A-Za-z\s]{2,30}):\s+(.+)$/);
  if (colonMatch && colonMatch[1].split(" ").length <= 4) {
    return `**${colonMatch[1]}:** ${colonMatch[2]}`;
  }

  return trimmed;
}

export function toBulletItems(text: string): string[] {
  const trimmed = text.trim();
  if (!trimmed) return [];

  const lines = trimmed.split("\n").map((l) => l.trim()).filter(Boolean);
  const bulletLines = lines.filter((l) => BULLET_PREFIX.test(l));

  if (bulletLines.length > 0) {
    return bulletLines.map((l) => highlightBulletText(l.replace(BULLET_PREFIX, "")));
  }

  if (lines.length > 1 && lines.every((l) => l.length < 200)) {
    return lines.map(highlightBulletText);
  }

  const sentences = trimmed
    .split(SENTENCE_SPLIT)
    .map((s) => s.trim())
    .filter((s) => s.length > 0);

  if (sentences.length <= 1) {
    return [highlightBulletText(trimmed)];
  }

  return sentences.map(highlightBulletText);
}
