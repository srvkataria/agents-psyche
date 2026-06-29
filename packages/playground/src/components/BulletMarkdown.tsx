import { MarkdownText } from "./MarkdownText";
import { toBulletItems } from "../lib/formatBullets";

interface BulletMarkdownProps {
  /** Raw text — parsed into bullets when `items` is omitted */
  text?: string;
  /** Pre-parsed bullet strings */
  items?: string[];
  className?: string;
  bulletClassName?: string;
}

export function BulletMarkdown({ text, items: itemsProp, className, bulletClassName }: BulletMarkdownProps) {
  const items = itemsProp ?? toBulletItems(text ?? "");

  if (items.length === 0) return null;

  return (
    <ul className={`list-none space-y-2 ${className ?? ""}`}>
      {items.map((item, i) => (
        <li key={i} className={`flex gap-2 leading-relaxed ${bulletClassName ?? "text-sm text-gray-300"}`}>
          <span className="font-bold flex-shrink-0 select-none" style={{ color: "inherit", opacity: 0.5 }} aria-hidden>
            •
          </span>
          <span className="min-w-0 flex-1">
            <MarkdownText>{item}</MarkdownText>
          </span>
        </li>
      ))}
    </ul>
  );
}
