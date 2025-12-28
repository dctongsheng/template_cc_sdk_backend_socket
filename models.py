"""
数据模型定义
对应 Node.js 版本的 types.ts
"""
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field
from uuid import uuid4


class Chat(BaseModel):
    """聊天会话模型"""
    id: str = Field(default_factory=lambda: str(uuid4()))
    title: str
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now().isoformat())

    class Config:
        json_schema_extra = {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "title": "New Chat",
                "created_at": "2025-12-28T16:30:00",
                "updated_at": "2025-12-28T16:30:00",
            }
        }


class ChatMessage(BaseModel):
    """聊天消息模型"""
    id: str = Field(default_factory=lambda: str(uuid4()))
    chat_id: str
    role: Literal["user", "assistant"]
    content: str
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())

    class Config:
        json_schema_extra = {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440001",
                "chat_id": "550e8400-e29b-41d4-a716-446655440000",
                "role": "user",
                "content": "Hello, how are you?",
                "timestamp": "2025-12-28T16:30:00",
            }
        }


# WebSocket 消息类型（客户端 → 服务器）

class WSSubscribeMessage(BaseModel):
    """订阅聊天消息"""
    type: Literal["subscribe"]
    chatId: str


class WSChatMessage(BaseModel):
    """聊天消息"""
    type: Literal["chat"]
    content: str
    chatId: str


# WebSocket 消息类型（服务器 → 客户端）

class WSConnected(BaseModel):
    """连接成功消息"""
    type: Literal["connected"]
    message: str = "Connected to chat server"


class WSHistory(BaseModel):
    """历史消息"""
    type: Literal["history"]
    messages: list[ChatMessage]
    chatId: str


class WSUserMessage(BaseModel):
    """用户消息"""
    type: Literal["user_message"]
    content: str
    chatId: str


class WSAssistantMessage(BaseModel):
    """AI 回复消息"""
    type: Literal["assistant_message"]
    content: str
    chatId: str


class WSToolUse(BaseModel):
    """工具调用消息"""
    type: Literal["tool_use"]
    toolName: str
    toolId: str
    toolInput: dict
    chatId: str


class WSResult(BaseModel):
    """处理结果消息"""
    type: Literal["result"]
    success: bool
    chatId: str
    cost: float | None = None
    duration: int | None = None


class WSError(BaseModel):
    """错误消息"""
    type: Literal["error"]
    error: str
    chatId: str | None = None


# 联合类型（用于类型提示）
IncomingWSMessage = WSSubscribeMessage | WSChatMessage
OutgoingWSMessage = (
    WSConnected | WSHistory | WSUserMessage |
    WSAssistantMessage | WSToolUse | WSResult | WSError
)
