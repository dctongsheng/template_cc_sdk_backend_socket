"""
内存数据存储
对应 Node.js 版本的 chat-store.ts
"""
from datetime import datetime
from typing import Dict, List
from models import Chat, ChatMessage


class ChatStore:
    """简单的内存存储类，用于管理聊天和消息"""

    def __init__(self):
        self.chats: Dict[str, Chat] = {}
        self.messages: Dict[str, List[ChatMessage]] = {}

    def create_chat(self, title: str | None = None) -> Chat:
        """创建新聊天"""
        chat = Chat(
            title=title or "New Chat",
            created_at=datetime.now().isoformat(),
            updated_at=datetime.now().isoformat()
        )
        self.chats[chat.id] = chat
        self.messages[chat.id] = []
        return chat

    def get_chat(self, chat_id: str) -> Chat | None:
        """获取单个聊天"""
        return self.chats.get(chat_id)

    def get_all_chats(self) -> List[Chat]:
        """获取所有聊天，按更新时间倒序排列"""
        return sorted(
            list(self.chats.values()),
            key=lambda c: c.updated_at,
            reverse=True
        )

    def update_chat_title(self, chat_id: str, title: str) -> Chat | None:
        """更新聊天标题"""
        chat = self.chats.get(chat_id)
        if chat:
            chat.title = title
            chat.updated_at = datetime.now().isoformat()
        return chat

    def delete_chat(self, chat_id: str) -> bool:
        """删除聊天"""
        if chat_id in self.messages:
            del self.messages[chat_id]
        return self.chats.pop(chat_id, None) is not None

    def add_message(
        self,
        chat_id: str,
        role: str,
        content: str
    ) -> ChatMessage:
        """添加消息到聊天"""
        if chat_id not in self.messages:
            raise ValueError(f"Chat {chat_id} not found")

        message = ChatMessage(
            chat_id=chat_id,
            role=role,
            content=content,
            timestamp=datetime.now().isoformat()
        )
        self.messages[chat_id].append(message)

        # 更新聊天的 updated_at 时间戳
        chat = self.chats.get(chat_id)
        if chat:
            chat.updated_at = message.timestamp

            # 自动生成标题：如果标题是 "New Chat" 且这是第一条用户消息
            if chat.title == "New Chat" and role == "user":
                chat.title = content[:50] + ("..." if len(content) > 50 else "")

        return message

    def get_messages(self, chat_id: str) -> List[ChatMessage]:
        """获取聊天的所有消息"""
        return self.messages.get(chat_id, [])


# 单例实例
chat_store = ChatStore()
