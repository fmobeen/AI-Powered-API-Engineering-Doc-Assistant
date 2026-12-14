import { useEffect, useRef, useState, type FormEvent } from "react";
import { ArrowDown, ArrowUp, BookOpenCheck, CircleHelp, Sparkles } from "lucide-react";
import type { ChatMessage as ChatMessageData, DocumentItem } from "../types/rag";
import { ChatMessage } from "./ChatMessage";

const STARTERS = [
  { icon: "01", label: "How do I authenticate requests?", prompt: "How do I authenticate requests?" },
  { icon: "02", label: "Show a sample POST request and error codes", prompt: "Show sample POST request body and error codes." },
  { icon: "03", label: "What are the rate limits?", prompt: "What are the API rate limits and how are they communicated?" },
];

interface ChatPanelProps {
  documents: DocumentItem[];
  selectedDocId: string;
  onSelectDoc: (id: string) => void;
  onSubmit: (question: string) => Promise<ChatMessageData>;
}

export function ChatPanel({ documents, selectedDocId, onSelectDoc, onSubmit }: ChatPanelProps) {
  const [messages, setMessages] = useState<ChatMessageData[]>([]);
  const [question, setQuestion] = useState("");
  const [sending, setSending] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, sending]);

  async function submit(value: string) {
    const text = value.trim();
    if (!text || sending) return;
    setQuestion("");
    setMessages((current) => [...current, { id: crypto.randomUUID(), role: "user", content: text }]);
    setSending(true);
    try {
      const answer = await onSubmit(text);
      setMessages((current) => [...current, answer]);
    } catch (error) {
      setMessages((current) => [
        ...current,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          content: `**The request could not be completed.** ${error instanceof Error ? error.message : "Unexpected error."}`,
        },
      ]);
    } finally {
      setSending(false);
      inputRef.current?.focus();
    }
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void submit(question);
  }

  return (
    <main className="chat-panel">
      <header className="topbar">
        <div><div className="topbar-title">Documentation assistant</div><div className="topbar-subtitle">Ask anything about your APIs and engineering docs</div></div>
        <label className="filter-select">
          <BookOpenCheck size={15} />
          <select value={selectedDocId} onChange={(event) => onSelectDoc(event.target.value)} aria-label="Filter by document">
            <option value="">All documents</option>
            {documents.map((document) => <option key={document.id} value={document.id}>{document.name}</option>)}
          </select>
        </label>
      </header>

      <div className="conversation" ref={scrollRef}>
        {messages.length === 0 ? (
          <div className="welcome">
            <div className="welcome-icon"><Sparkles size={20} /></div>
            <div className="eyebrow"><span className="eyebrow-line" /> YOUR ENGINEERING COPILOT <span className="eyebrow-line" /></div>
            <h1>Answers live in your docs.<br /><span>Let’s find them.</span></h1>
            <p className="welcome-copy">
              Ask questions about your API specs and engineering guides. Every answer is grounded in your indexed documentation.
            </p>
            {documents.length === 0 && <div className="welcome-hint"><CircleHelp size={14} /> Upload docs or load the sample API to get started.</div>}
            <div className="starter-grid">
              {STARTERS.map((starter) => (
                <button key={starter.prompt} className="starter-card" onClick={() => void submit(starter.prompt)} disabled={sending}>
                  <span className="starter-number">{starter.icon}</span>
                  <span>{starter.label}</span><ArrowUp size={14} className="starter-arrow" />
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="message-list">
            {messages.map((message) => <ChatMessage key={message.id} message={message} />)}
            {sending && <div className="typing-indicator"><span /><span /><span /> Searching your documentation…</div>}
          </div>
        )}
      </div>

      <div className="composer-wrap">
        {messages.length > 0 && <button className="new-question" onClick={() => scrollRef.current?.scrollTo({ top: 0, behavior: "smooth" })}><ArrowDown size={13} /> Conversation</button>}
        <form className="composer" onSubmit={handleSubmit}>
          <textarea
            ref={inputRef}
            rows={1}
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); void submit(question); }
            }}
            placeholder="Ask a question about your documentation…"
            aria-label="Ask a documentation question"
          />
          <button type="submit" className="send-button" disabled={!question.trim() || sending} aria-label="Send question">
            <ArrowUp size={17} />
          </button>
        </form>
        <div className="composer-note">AI can make mistakes. Verify critical details in the cited source documents.</div>
      </div>
    </main>
  );
}
