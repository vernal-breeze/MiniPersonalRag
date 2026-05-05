import Markdown from "react-markdown";
import type { Source } from "../types";

interface Props {
  msg: { role: string; content: string; sources?: Source[]; timestamp?: string };
}

export default function MessageBubble({ msg }: Props) {
  const isUser = msg.role === "user";

  let sourcesEl = null;
  if (msg.sources && msg.sources.length > 0) {
    sourcesEl = (
      <div className="sources">
        <strong>📎 参考来源：</strong>
        <ul>
          {msg.sources.map((s, i) => {
            const page = s.page ? `，第${s.page}页` : "";
            return (
              <li key={i}>
                {s.source}
                {page}
              </li>
            );
          })}
        </ul>
      </div>
    );
  }

  return (
    <div className={`msg ${msg.role}`}>
      <div>
        <div className="bubble">
          {isUser ? (
            <p style={{ whiteSpace: "pre-wrap" }}>{msg.content}</p>
          ) : (
            <Markdown>{msg.content}</Markdown>
          )}
          {sourcesEl}
        </div>
        {msg.timestamp && <div className="time">{msg.timestamp}</div>}
      </div>
    </div>
  );
}
