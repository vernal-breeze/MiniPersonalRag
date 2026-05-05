import type { Session, ChatRequest, ChatResponse } from "../types";

const BASE_URL = "/api";

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(BASE_URL + url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error((data as { detail?: string }).detail || res.statusText);
  }
  return res.json();
}

/** 获取所有会话 */
export function getSessions(): Promise<Session[]> {
  return request<Session[]>("/sessions");
}

/** 创建会话 */
export function createSession(title = "新会话"): Promise<Session> {
  return request<Session>("/sessions", {
    method: "POST",
    body: JSON.stringify({ title }),
  });
}

/** 获取单个会话 */
export function getSession(id: string): Promise<Session> {
  return request<Session>(`/sessions/${id}`);
}

/** 删除会话 */
export function deleteSession(id: string): Promise<void> {
  return request<void>(`/sessions/${id}`, { method: "DELETE" });
}

/** 重命名会话 */
export function renameSession(id: string, title: string): Promise<void> {
  return request<void>(`/sessions/${id}/rename`, {
    method: "PUT",
    body: JSON.stringify({ title }),
  });
}

/** 导出会话（触发下载） */
export function exportSession(id: string): void {
  window.open(`${BASE_URL}/sessions/${id}/export`, "_blank");
}

/** 发送消息 */
export function sendChat(req: ChatRequest): Promise<ChatResponse> {
  return request<ChatResponse>("/chat", {
    method: "POST",
    body: JSON.stringify(req),
  });
}
