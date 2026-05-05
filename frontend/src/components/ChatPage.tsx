import { useState, useRef, useEffect } from "react";
import type { Message } from "../types";
import { sendChat, createSession } from "../api";
import MessageBubble from "./MessageBubble";

interface Props {
  sessionId: string | null;
  onBack: () => void;
}

export default function ChatPage({ sessionId, onBack }: Props) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [title, setTitle] = useState("MiniRAG");
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const endRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    if (!sessionId) {
      setMessages([]);
      setTitle("MiniRAG");
      return;
    }
    fetch(`/api/sessions/${sessionId}`)
      .then((r) => r.json())
      .then((s) => { setTitle(s.title); setMessages(s.messages || []); })
      .catch(() => {});
  }, [sessionId]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  // 键盘收起时自动滚到底部
  useEffect(() => {
    const handleResize = () => {
      setTimeout(() => {
        endRef.current?.scrollIntoView({ behavior: "smooth" });
      }, 100);
    };
    window.visualViewport?.addEventListener("resize", handleResize);
    return () => window.visualViewport?.removeEventListener("resize", handleResize);
  }, []);

  const sendMessage = async () => {
    const question = input.trim();
    if (!question || loading) return;

    let sid = sessionId;
    if (!sid) {
      try {
        const s = await createSession();
        sid = s.id;
      } catch { return; }
    }

    setInput("");
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
      textareaRef.current.blur(); // 收起键盘
    }

    const userMsg: Message = {
      role: "user", content: question, sources: [],
      timestamp: new Date().toLocaleString("zh-CN", { hour12: false }),
    };
    setMessages((p) => [...p, userMsg]);
    setLoading(true);

    try {
      const data = await sendChat({ session_id: sid, question });
      setMessages((p) => [...p, {
        role: "assistant", content: data.answer, sources: data.sources || [],
        timestamp: new Date().toLocaleString("zh-CN", { hour12: false }),
      }]);
      if (data.session) setTitle(data.session.title);
    } catch (e) {
      setMessages((p) => [...p, {
        role: "assistant",
        content: "❌ " + (e instanceof Error ? e.message : "请求失败"),
        sources: [], timestamp: "",
      }]);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const handleInput = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setInput(e.target.value);
    e.target.style.height = "auto";
    e.target.style.height = Math.min(e.target.scrollHeight, 100) + "px";
  };

  const isEmpty = messages.length === 0 && !loading;

  return (
    <div className="chat-page">
      {/* 顶部栏 */}
      <div className="top-bar">
        <button className="back-btn" onClick={onBack}>←</button>
        <div className="title">{title}</div>
      </div>

      {/* 消息列表 */}
      <div className={`messages${isEmpty ? " is-empty" : ""}`}>
        {isEmpty ? (
          <div className="empty-state">
            <div className="icon">💬</div>
            <p>输入问题开始对话</p>
          </div>
        ) : (
          messages.map((m, i) => <MessageBubble key={i} msg={m} />)
        )}
        {loading && <div className="typing">🤖 正在思考<span className="dots"></span></div>}
        <div ref={endRef} />
      </div>

      {/* 输入区 */}
      <div className="input-bar">
        <textarea
          ref={textareaRef}
          value={input}
          onChange={handleInput}
          onKeyDown={handleKeyDown}
          placeholder="输入问题..."
          rows={1}
          disabled={loading}
        />
        <button className="send-btn" onClick={sendMessage} disabled={loading || !input.trim()}>
          ➤
        </button>
      </div>
    </div>
  );
}
