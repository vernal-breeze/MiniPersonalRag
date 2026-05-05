"""
会话存储服务

本地 JSON 文件存储会话和消息历史
"""

import json
import uuid
from datetime import datetime
from pathlib import Path
from dataclasses import dataclass, field


DATA_DIR = Path(__file__).parent.parent / "data"
SESSIONS_FILE = DATA_DIR / "sessions.json"


@dataclass
class Message:
    role: str
    content: str
    sources: list = field(default_factory=list)
    timestamp: str = ""

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@dataclass
class Session:
    id: str = ""
    title: str = "新会话"
    created_at: str = ""
    updated_at: str = ""
    messages: list = field(default_factory=list)

    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())[:8]
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if not self.created_at:
            self.created_at = now
        if not self.updated_at:
            self.updated_at = now

    def add_message(self, role: str, content: str, sources: list = None):
        self.messages.append(Message(role=role, content=content, sources=sources or []))
        self.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def rename(self, new_title: str):
        self.title = new_title
        self.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def to_dict(self):
        return {
            "id": self.id, "title": self.title,
            "created_at": self.created_at, "updated_at": self.updated_at,
            "messages": [
                {"role": m.role, "content": m.content, "sources": m.sources, "timestamp": m.timestamp}
                for m in self.messages
            ],
        }

    @classmethod
    def from_dict(cls, data: dict):
        session = cls(id=data["id"], title=data["title"],
                       created_at=data["created_at"], updated_at=data["updated_at"])
        for m in data.get("messages", []):
            session.messages.append(Message(
                role=m["role"], content=m["content"],
                sources=m.get("sources", []), timestamp=m.get("timestamp", "")))
        return session


class SessionStore:
    def __init__(self):
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        self._sessions: dict[str, Session] = {}
        self._load()

    def _load(self):
        if SESSIONS_FILE.exists():
            try:
                with open(SESSIONS_FILE, "r", encoding="utf-8") as f:
                    for item in json.load(f):
                        s = Session.from_dict(item)
                        self._sessions[s.id] = s
            except (json.JSONDecodeError, KeyError):
                self._sessions = {}

    def _save(self):
        with open(SESSIONS_FILE, "w", encoding="utf-8") as f:
            json.dump([s.to_dict() for s in self._sessions.values()], f, ensure_ascii=False, indent=2)

    def save(self):
        self._save()

    def create_session(self, title: str = "新会话") -> Session:
        session = Session(title=title)
        self._sessions[session.id] = session
        self._save()
        return session

    def get_session(self, session_id: str) -> Session | None:
        return self._sessions.get(session_id)

    def get_all_sessions(self) -> list[Session]:
        return sorted(self._sessions.values(), key=lambda s: s.updated_at, reverse=True)

    def delete_session(self, session_id: str) -> bool:
        if session_id in self._sessions:
            del self._sessions[session_id]
            self._save()
            return True
        return False

    def rename_session(self, session_id: str, new_title: str) -> bool:
        session = self._sessions.get(session_id)
        if session:
            session.rename(new_title)
            self._save()
            return True
        return False

    def export_session(self, session_id: str, filepath: str) -> bool:
        session = self._sessions.get(session_id)
        if not session:
            return False
        lines = [f"# {session.title}", "", f"> 创建时间：{session.created_at}  |  更新时间：{session.updated_at}", "", "---", ""]
        for msg in session.messages:
            role_label = "👤 用户" if msg.role == "user" else "🤖 助手"
            lines += [f"### {role_label}", "", msg.content, ""]
            if msg.sources:
                lines += ["📎 **参考来源：**"]
                for i, src in enumerate(msg.sources, 1):
                    page_info = f"，第{src['page']}页" if src.get("page") else ""
                    lines.append(f"  {i}. {src['source']}{page_info}")
                lines.append("")
            lines += ["---", ""]
        try:
            Path(filepath).write_text("\n".join(lines), encoding="utf-8")
            return True
        except Exception:
            return False
