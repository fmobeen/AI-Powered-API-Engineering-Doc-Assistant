export interface DocumentItem {
  id: string;
  name: string;
  file_type: string;
  chunk_count: number;
  created_at: string;
}

export interface Citation {
  document_id: string;
  document_name: string;
  label: string;
  preview: string;
  similarity: number;
}

export interface ChatResponse {
  answer: string;
  citations: Citation[];
  grounded: boolean;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
}
