import React from "react";

interface HighlightedTextProps {
  text: string;
  phrases: string[];
}

export function HighlightedText({ text, phrases }: HighlightedTextProps) {
  const validPhrases = phrases
    .map((p) => p.trim())
    .filter((p) => p.length >= 3)
    .sort((a, b) => b.length - a.length);

  if (!text || validPhrases.length === 0) {
    return <span className="whitespace-pre-wrap break-words">{text}</span>;
  }

  const escaped = validPhrases.map((p) => p.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  const regex = new RegExp(`(${escaped.join("|")})`, "gi");
  const parts = text.split(regex);

  return (
    <span className="whitespace-pre-wrap break-words">
      {parts.map((part, idx) => {
        const isMatch = validPhrases.some((p) => p.toLowerCase() === part.toLowerCase());
        if (isMatch) {
          return (
            <mark
              key={idx}
              className="rounded bg-amber-500/25 px-1 py-0.5 text-amber-200 border border-amber-500/40 font-medium"
            >
              {part}
            </mark>
          );
        }
        return <React.Fragment key={idx}>{part}</React.Fragment>;
      })}
    </span>
  );
}
