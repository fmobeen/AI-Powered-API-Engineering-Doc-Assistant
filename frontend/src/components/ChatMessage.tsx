import { Bot, UserRound } from "lucide-react";
import type { ChatMessage as ChatMessageData } from "../types/rag";
import { CitationPill } from "./CitationPill";
import { MarkdownAnswer } from "./MarkdownAnswer";

export function ChatMessage({ message }: { message: ChatMessageData }) {
  const isAssistant = message.role === "assistant";

  return (
    <article className={`message-row ${isAssistant ? "" : "message-user"}`}>
      <div className={`message-avatar ${isAssistant ? "avatar-assistant" : "avatar-user"}`}>
        {isAssistant ? <Bot size={16} /> : <UserRound size={16} />}
      </div>
      <div className="message-content">
        <div className="message-author">{isAssistant ? "Devdocs AI" : "You"}</div>
        {isAssistant ? (
          <MarkdownAnswer content={message.content} />
        ) : (
          <p className="user-message-text">{message.content}</p>
        )}
        {message.citations && message.citations.length > 0 && (
          <div className="citations">
            <div className="citation-heading">SOURCES <span>{message.citations.length}</span></div>
            {message.citations.map((citation, index) => (
              <CitationPill key={`${citation.document_id}-${citation.label}`} citation={citation} index={index} />
            ))}
          </div>
        )}
      </div>
    </article>
  );
}
