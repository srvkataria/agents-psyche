import { Fragment, type ReactNode } from "react";

/** Inline markdown: **bold**, *italic*, and line breaks. */
const INLINE_PATTERN = /(\*\*(.+?)\*\*|\*(.+?)\*)/g;

function renderInline(text: string): ReactNode[] {
  const nodes: ReactNode[] = [];
  let lastIndex = 0;
  let key = 0;

  for (const match of text.matchAll(INLINE_PATTERN)) {
    const index = match.index ?? 0;
    if (index > lastIndex) {
      nodes.push(<Fragment key={key++}>{text.slice(lastIndex, index)}</Fragment>);
    }
    if (match[2] !== undefined) {
      nodes.push(
        <strong key={key++} className="font-semibold text-gray-100">
          {match[2]}
        </strong>,
      );
    } else if (match[3] !== undefined) {
      nodes.push(
        <em key={key++} className="italic text-gray-200">
          {match[3]}
        </em>,
      );
    }
    lastIndex = index + match[0].length;
  }

  if (lastIndex < text.length) {
    nodes.push(<Fragment key={key++}>{text.slice(lastIndex)}</Fragment>);
  }

  return nodes.length > 0 ? nodes : [text];
}

interface MarkdownTextProps {
  children: string;
  className?: string;
}

export function MarkdownText({ children, className }: MarkdownTextProps) {
  const paragraphs = children.split(/\n{2,}/);

  return (
    <span className={className}>
      {paragraphs.map((paragraph, i) => (
        <span key={i} className={i > 0 ? "mt-3 block" : "block"}>
          {paragraph.split("\n").map((line, j) => (
            <Fragment key={j}>
              {j > 0 && <br />}
              {renderInline(line)}
            </Fragment>
          ))}
        </span>
      ))}
    </span>
  );
}
