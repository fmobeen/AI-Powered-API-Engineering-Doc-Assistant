import { useState } from "react";
import { ChevronDown, ChevronUp, FileText } from "lucide-react";
import type { Citation } from "../types/rag";

interface CitationPillProps {
  citation: Citation;
  index: number;
}

export function CitationPill({ citation, index }: CitationPillProps) {
  const [expanded, setExpanded] = useState(false);
  const percent = Math.round(citation.similarity * 100);

  return (
    <div className="citation-card">
      <button
        className="citation-toggle"
        onClick={() => setExpanded((current) => !current)}
        aria-expanded={expanded}
      >
        <span className="citation-index">{index + 1}</span>
        <FileText size={14} className="shrink-0 text-accent" />
        <span className="min-w-0 flex-1 truncate text-left">
          <span className="block truncate text-xs font-medium text-slate-200">{citation.label}</span>
          <span className="block truncate text-[11px] text-slate-500">{citation.document_name}</span>
        </span>
        <span className="similarity">{percent}% match</span>
        {expanded ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
      </button>
      {expanded && <p className="citation-preview">{citation.preview}</p>}
    </div>
  );
}
