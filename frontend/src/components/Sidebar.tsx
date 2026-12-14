import { useRef, useState, type DragEvent } from "react";
import {
  BookOpen, Check, ChevronDown, CircleHelp, FileCode2, FileText, LoaderCircle,
  Plus, Sparkles, Trash2, UploadCloud, X,
} from "lucide-react";
import type { DocumentItem } from "../types/rag";

interface SidebarProps {
  documents: DocumentItem[];
  selectedDocId: string;
  busy: boolean;
  onSelectDoc: (id: string) => void;
  onUpload: (file: File) => Promise<void>;
  onSeed: () => Promise<void>;
  onDelete: (document: DocumentItem) => Promise<void>;
}

export function Sidebar({
  documents, selectedDocId, busy, onSelectDoc, onUpload, onSeed, onDelete,
}: SidebarProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState<string | null>(null);

  function upload(file?: File) {
    if (file) void onUpload(file);
  }

  function handleDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setDragging(false);
    upload(event.dataTransfer.files[0]);
  }

  return (
    <aside className="sidebar">
      <div className="brand">
        <div className="brand-mark"><BookOpen size={18} /></div>
        <div><div className="brand-title">devdocs<span> AI</span></div><div className="brand-caption">ENGINEERING KNOWLEDGE</div></div>
      </div>

      <div className="workspace-label">WORKSPACE</div>
      <button className="nav-item nav-active"><FileCode2 size={16} /> Documentation <span className="nav-count">{documents.length}</span></button>

      <div className="section-row">
        <div className="section-title">YOUR LIBRARY <span>{documents.length}</span></div>
        <button className="icon-button" aria-label="Upload a document" onClick={() => inputRef.current?.click()}><Plus size={16} /></button>
      </div>

      <div
        className={`drop-zone ${dragging ? "drop-zone-active" : ""} ${busy ? "drop-zone-busy" : ""}`}
        onDragOver={(event) => { event.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        onClick={() => !busy && inputRef.current?.click()}
        role="button"
        tabIndex={0}
        onKeyDown={(event) => { if (event.key === "Enter" || event.key === " ") inputRef.current?.click(); }}
      >
        {busy ? <LoaderCircle size={18} className="animate-spin text-accent" /> : <UploadCloud size={18} />}
        <span>{busy ? "Indexing document…" : "Drop docs here or browse"}</span>
        <span className="drop-types">.YAML · .JSON · .MD</span>
        <input
          ref={inputRef}
          type="file"
          accept=".yaml,.yml,.json,.md"
          className="hidden"
          onChange={(event) => { upload(event.target.files?.[0]); event.currentTarget.value = ""; }}
        />
      </div>

      <div className="document-list">
        {documents.length === 0 ? (
          <div className="empty-library"><FileText size={19} /><span>Your indexed documents will appear here.</span></div>
        ) : documents.map((document) => (
          <div key={document.id} className={`document-item ${selectedDocId === document.id ? "document-selected" : ""}`}>
            <button className="document-main" onClick={() => onSelectDoc(selectedDocId === document.id ? "" : document.id)}>
              {document.file_type === "openapi" ? <FileCode2 size={15} /> : <FileText size={15} />}
              <span className="document-name">{document.name}</span>
              <span className="document-chunks">{document.chunk_count}</span>
            </button>
            {confirmDelete === document.id ? (
              <span className="delete-confirm">
                <button aria-label={`Confirm deleting ${document.name}`} onClick={() => { void onDelete(document); setConfirmDelete(null); }}><Check size={14} /></button>
                <button aria-label="Cancel delete" onClick={() => setConfirmDelete(null)}><X size={14} /></button>
              </span>
            ) : (
              <button className="delete-button" aria-label={`Delete ${document.name}`} onClick={() => setConfirmDelete(document.id)}><Trash2 size={14} /></button>
            )}
          </div>
        ))}
      </div>

      <div className="sidebar-bottom">
        <button className="seed-button" disabled={busy} onClick={() => void onSeed()}>
          <Sparkles size={15} /> Load sample API docs <ChevronDown size={14} />
        </button>
        <div className="sidebar-help"><CircleHelp size={15} /> Grounded answers from your docs</div>
      </div>
    </aside>
  );
}
