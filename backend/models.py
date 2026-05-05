"""Pydantic 请求/响应模型"""

from pydantic import BaseModel


class CreateSessionRequest(BaseModel):
    title: str = "新会话"


class RenameRequest(BaseModel):
    title: str


class ChatRequest(BaseModel):
    session_id: str
    question: str
