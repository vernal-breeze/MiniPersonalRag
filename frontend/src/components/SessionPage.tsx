import { useState, useEffect, useCallback } from "react";
import type { Session } from "../types";
import { getSessions, createSession, renameSession, deleteSession, exportSession } from "../api";

interface Props {
  onSelect: (id: string) => void;
}

export default function SessionPage({ onSelect }: Props) {
  const [sessions, setSessions] = useState<Session[]>([]);
  const [renameId, setRenameId] = useState<string | null>(null);
  const [deleteId, setDeleteId] = useState<string | null>(null);
  const [newTitle, setNewTitle] = useState("");

  const load = useCallback(async () => {
    try {
      const data = await getSessions();
      setSessions(data);
    } catch { /* ignore */ }
  }, []);

  useEffect(() => { load(); }, [load]);

  const handleNew = async () => {
    try {
      const s = await createSession();
      onSelect(s.id);
    } catch { /* ignore */ }
  };

  const handleRename = async () => {
    if (!renameId || !newTitle.trim()) return;
    await renameSession(renameId, newTitle.trim());
    setRenameId(null);
    load();
  };

  const handleDelete = async () => {
    if (!deleteId) return;
    await deleteSession(deleteId);
    setDeleteId(null);
    load();
  };

  return (
    <div className="session-page">
      {/* 顶部栏 */}
      <div className="top-bar">
        <div className="title">📚 MiniRAG</div>
      </div>

      {/* 新建按钮 */}
      <button className="new-session-btn" onClick={handleNew}>＋ 新建会话</button>

      {/* 列表 */}
      {sessions.length === 0 ? (
        <div className="empty-state">
          <div className="icon">📂</div>
          <p>暂无会话<br />点击上方按钮创建</p>
        </div>
      ) : (
        <div className="session-list">
          {sessions.map((s) => (
            <div key={s.id} className="session-item" onClick={() => onSelect(s.id)}>
              <div className="s-title">{s.title}</div>
              <div className="s-meta">💬 {s.messages.length} 条 · {s.updated_at?.substring(0, 10)}</div>
              <div className="s-actions">
                <button onClick={(e) => { e.stopPropagation(); setNewTitle(s.title); setRenameId(s.id); }}>✏️</button>
                <button onClick={(e) => { e.stopPropagation(); exportSession(s.id); }}>📥</button>
                <button className="del" onClick={(e) => { e.stopPropagation(); setDeleteId(s.id); }}>🗑️</button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* 重命名弹窗 */}
      {renameId && (
        <div className="modal-mask" onClick={() => setRenameId(null)}>
          <div className="modal-box" onClick={(e) => e.stopPropagation()}>
            <h3>重命名</h3>
            <input value={newTitle} onChange={(e) => setNewTitle(e.target.value)}
                   onKeyDown={(e) => e.key === "Enter" && handleRename()} autoFocus />
            <div className="btns">
              <button className="m-btn-cancel" onClick={() => setRenameId(null)}>取消</button>
              <button className="m-btn-confirm" onClick={handleRename}>确认</button>
            </div>
          </div>
        </div>
      )}

      {/* 删除确认弹窗 */}
      {deleteId && (
        <div className="modal-mask" onClick={() => setDeleteId(null)}>
          <div className="modal-box" onClick={(e) => e.stopPropagation()}>
            <h3>确认删除</h3>
            <p style={{ fontSize: 14, color: "var(--text2)" }}>此操作不可撤销。</p>
            <div className="btns">
              <button className="m-btn-cancel" onClick={() => setDeleteId(null)}>取消</button>
              <button className="m-btn-danger" onClick={handleDelete}>删除</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
