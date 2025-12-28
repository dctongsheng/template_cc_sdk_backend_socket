"""
会话管理
对应 Node.js 版本的 session.py
"""
import asyncio
import json
from typing import Set
from fastapi import WebSocket
from models import ChatMessage, OutgoingWSMessage
from chat_store import chat_store
from agent_client import AgentSession


class Session:
    """
    管理单个聊天会话
    每个 Chat 对应一个 Session，管理长连接的 Agent 和订阅者
    """

    def __init__(self, chat_id: str):
        self.chat_id = chat_id
        self.subscribers: Set[WebSocket] = set()
        self.agent_session = AgentSession()
        self.is_listening = False
        self.listen_task = None

    async def start_listening(self):
        """启动后台任务，监听 Agent 输出"""
        if self.is_listening:
            return

        self.is_listening = True
        try:
            async for message in self.agent_session.get_output_stream():
                await self.handle_sdk_message(message)
        except Exception as e:
            print(f"Error in session {self.chat_id}: {e}")
            await self.broadcast_error(str(e))
        finally:
            # 监听完成后重置标志
            self.is_listening = False

    async def send_message(self, content: str):
        """
        发送用户消息
        1. 保存到数据库
        2. 广播给所有订阅者
        3. 发送给 Agent
        4. 启动监听（每次都启动）
        """
        # 1. 保存到数据库
        chat_store.add_message(self.chat_id, "user", content)

        # 2. 广播给所有订阅者
        await self.broadcast({
            "type": "user_message",
            "content": content,
            "chatId": self.chat_id
        })

        # 3. 发送给 Agent
        await self.agent_session.send_message(content)

        # 4. 启动监听（每次都启动新的监听任务）
        if not self.is_listening:
            self.listen_task = asyncio.create_task(self.start_listening())

    async def handle_sdk_message(self, message: dict):
        """处理 Agent SDK 的输出消息"""
        msg_type = message.get("type")

        if msg_type == "assistant":
            # AI 回复消息
            self._handle_assistant_message(message)

        elif msg_type == "result":
            # Agent 执行完成
            await self._handle_result(message)

        # 可以根据需要添加更多消息类型的处理

    def _handle_assistant_message(self, message: dict):
        """处理 assistant 类型的消息"""
        inner_message = message.get("message", {})
        content = inner_message.get("content")

        if isinstance(content, str):
            # 简单文本消息
            chat_store.add_message(self.chat_id, "assistant", content)
            asyncio.create_task(self.broadcast({
                "type": "assistant_message",
                "content": content,
                "chatId": self.chat_id
            }))

        elif isinstance(content, list):
            # 结构化内容（包含文本和工具调用）
            for block in content:
                if block.get("type") == "text":
                    text = block.get("text", "")
                    chat_store.add_message(self.chat_id, "assistant", text)
                    asyncio.create_task(self.broadcast({
                        "type": "assistant_message",
                        "content": text,
                        "chatId": self.chat_id
                    }))

                elif block.get("type") == "tool_use":
                    # 工具调用
                    asyncio.create_task(self.broadcast({
                        "type": "tool_use",
                        "toolName": block.get("name"),
                        "toolId": block.get("id"),
                        "toolInput": block.get("input", {}),
                        "chatId": self.chat_id
                    }))

    async def _handle_result(self, message: dict):
        """处理 result 类型的消息"""
        await self.broadcast({
            "type": "result",
            "success": message.get("subtype") == "success",
            "chatId": self.chat_id,
            "cost": message.get("total_cost_usd"),
            "duration": message.get("duration_ms")
        })

    def subscribe(self, client: WebSocket):
        """订阅者加入"""
        self.subscribers.add(client)

    def unsubscribe(self, client: WebSocket):
        """订阅者离开"""
        self.subscribers.discard(client)

    def has_subscribers(self) -> bool:
        """是否有订阅者"""
        return len(self.subscribers) > 0

    async def broadcast(self, message: dict):
        """广播消息给所有订阅者"""
        # 将 Pydantic 模型转换为字典（如果有）
        if "messages" in message and isinstance(message["messages"], list):
            message["messages"] = [m if isinstance(m, dict) else m.model_dump() for m in message["messages"]]

        message_str = json.dumps(message)

        # 创建副本以避免迭代时修改集合
        subscribers_copy = list(self.subscribers)

        for client in subscribers_copy:
            try:
                await client.send_text(message_str)
            except Exception as e:
                # 静默移除已断开的连接，不打印错误（避免日志噪音）
                self.subscribers.discard(client)

    async def broadcast_error(self, error: str):
        """广播错误消息"""
        await self.broadcast({
            "type": "error",
            "error": error,
            "chatId": self.chat_id
        })

    async def close(self):
        """关闭会话"""
        await self.agent_session.close()
        if self.listen_task:
            self.listen_task.cancel()
            try:
                await self.listen_task
            except asyncio.CancelledError:
                pass
