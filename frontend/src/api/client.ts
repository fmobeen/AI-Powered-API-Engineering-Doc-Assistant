import type { ChatResponse, DocumentItem } from "../types/rag";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, init);
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const body: { detail?: string } = await response.json();
      detail = body.detail ?? detail;
    } catch {
      // Keep the useful status message when the server does not return JSON.
    }
    throw new Error(detail);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

export const api = {
  listDocuments: () => request<DocumentItem[]>("/api/docs"),

  uploadDocument: (file: File) => {
    const formData = new FormData();
    formData.append("file", file);
    return request<DocumentItem>("/api/docs/upload", { method: "POST", body: formData });
  },

  seedDocuments: () =>
    request<{ indexed: DocumentItem[] }>("/api/docs/seed", { method: "POST" }),

  deleteDocument: (id: string) =>
    request<void>(`/api/docs/${encodeURIComponent(id)}`, { method: "DELETE" }),

  query: (question: string, docId?: string) =>
    request<ChatResponse>("/api/chat/query", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, doc_id: docId || null }),
    }),
};
