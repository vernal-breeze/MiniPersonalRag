/** 会话消息 */
export interface Message {
  role: "user" | "assistant";
  content: string;
  sources: Source[];
  timestamp: string;
}

/** RAG 引用来源 */
export interface Source {
  source: string;
  page: number;
  content: string;
  distance: number;
}

/** 会话 */
export interface Session {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  messages: Message[];
}

/** 聊天请求 */
export interface ChatRequest {
  session_id: string;
  question: string;
}

/** 聊天响应 */
export interface ChatResponse {
  answer: string;
  sources: Source[];
  session: Session;
}
