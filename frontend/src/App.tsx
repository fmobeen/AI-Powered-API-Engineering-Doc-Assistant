import { useCallback, useEffect, useState } from "react";
import { AlertCircle, X } from "lucide-react";
import { api } from "./api/client";
import { ChatPanel } from "./components/ChatPanel";
import { Sidebar } from "./components/Sidebar";
import type { ChatMessage, DocumentItem } from "./types/rag";

function messageFromError(error: unknown): string {
  return error instanceof Error ? error.message : "An unexpected error occurred.";
}

export default function App() {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [selectedDocId, setSelectedDocId] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const refreshDocuments = useCallback(async () => {
    setDocuments(await api.listDocuments());
  }, []);

  useEffect(() => {
    void refreshDocuments().catch((reason: unknown) => setError(messageFromError(reason)));
  }, [refreshDocuments]);

  async function withBusy(action: () => Promise<void>) {
    setBusy(true);
    setError("");
    try {
      await action();
    } catch (reason) {
      setError(messageFromError(reason));
    } finally {
      setBusy(false);
    }
  }

  function upload(file: File) {
    return withBusy(async () => {
      await api.uploadDocument(file);
      await refreshDocuments();
    });
  }

  function seed() {
    return withBusy(async () => {
      await api.seedDocuments();
      await refreshDocuments();
    });
  }

  function removeDocument(document: DocumentItem) {
    return withBusy(async () => {
      await api.deleteDocument(document.id);
      setSelectedDocId((current) => current === document.id ? "" : current);
      await refreshDocuments();
    });
  }

  async function submit(question: string): Promise<ChatMessage> {
    const response = await api.query(question, selectedDocId || undefined);
    return {
      id: crypto.randomUUID(),
      role: "assistant",
      content: response.answer,
      citations: response.citations,
    };
  }

  return (
    <div className="app-shell">
      <Sidebar
        documents={documents}
        selectedDocId={selectedDocId}
        busy={busy}
        onSelectDoc={setSelectedDocId}
        onUpload={upload}
        onSeed={seed}
        onDelete={removeDocument}
      />
      <ChatPanel documents={documents} selectedDocId={selectedDocId} onSelectDoc={setSelectedDocId} onSubmit={submit} />
      {error && (
        <div className="toast-error" role="alert">
          <AlertCircle size={17} /><span>{error}</span>
          <button onClick={() => setError("")} aria-label="Dismiss error"><X size={15} /></button>
        </div>
      )}
    </div>
  );
}
