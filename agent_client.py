"""
Claude Agent SDK 封装
对应 Node.js 版本的 ai-client.ts

使用官方 Claude Agent SDK 的 ClaudeSDKClient 实现长连接会话
"""
import os
import asyncio
from typing import AsyncIterator, Optional
from pathlib import Path

# 导入 Claude Agent SDK
from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions
from claude_agent_sdk.types import (
    Message,
    AssistantMessage,
    ResultMessage,
    TextBlock,
    ToolUseBlock,
    ContentBlock,
)


SYSTEM_PROMPT = """You are a helpful AI assistant powered by Claude Code. You can help users with a wide variety of tasks including:

- Reading and writing files
- Running bash commands
- Searching and analyzing code
- Web search and research
- Coding and debugging
- Analysis and documentation

Be concise but thorough in your responses. When using tools, explain what you're doing and why."""


class AgentSession:
    """
    Agent 会话管理
    使用 Claude Agent SDK 的 ClaudeSDKClient 实现长连接会话
    """

    def __init__(self, working_dir: Optional[str] = None):
        """
        初始化 Agent 会话

        Args:
            working_dir: 工作目录，默认为当前目录
        """
        self.working_dir = working_dir or os.getcwd()
        self.client: Optional[ClaudeSDKClient] = None
        self._is_connected = False
        self._response_queue = asyncio.Queue()
        self._receive_task: Optional[asyncio.Task] = None

    def _get_system_prompt(self) -> str:
        """获取系统提示"""
        return SYSTEM_PROMPT

    def _get_allowed_tools(self) -> list[str]:
        """获取允许的工具列表"""
        return [
            "Read",
            "Write",
            "Edit",
            "MultiEdit",
            "Bash",
            "Grep",
            "Glob",
            "WebSearch",
            "WebFetch",
            "ToplevelAgent",  # 子 agent 支持
        ]

    async def _ensure_connected(self):
        """确保客户端已连接"""
        if self._is_connected and self.client:
            return

        # 配置 SDK 选项
        options = ClaudeAgentOptions(
            # 系统提示
            system_prompt=self._get_system_prompt(),

            # 允许的工具列表
            allowed_tools=self._get_allowed_tools(),

            # 权限模式：自动接受编辑
            permission_mode="acceptEdits",

            # 工作目录
            cwd=self.working_dir,

            # 模型配置
            model="claude-sonnet-4-5",
        )

        # 创建客户端
        self.client = ClaudeSDKClient(options=options)

        # 连接到 SDK（使用空 prompt 启动）
        await self.client.connect(prompt=None)

        # 启动后台接收任务
        self._receive_task = asyncio.create_task(self._receive_loop())

        self._is_connected = True
        print(f"AgentSession connected: working_dir={self.working_dir}")

    async def send_message(self, content: str) -> None:
        """
        发送用户消息到 Agent

        Args:
            content: 用户消息内容
        """
        await self._ensure_connected()

        # 使用 SDK 的 query 方法发送消息
        # session_id 用于跟踪会话上下文
        session_id = f"chat_{id(self)}"
        print(f"Sending message to Agent: session_id={session_id}, content={content[:50]}...")

        await self.client.query(
            prompt=content,
            session_id=session_id
        )

    async def get_output_stream(self) -> AsyncIterator[dict]:
        """
        获取 Agent 的输出流

        Returns:
            异步迭代器，产生格式化后的消息字典
        """
        await self._ensure_connected()

        # 从响应队列中获取消息
        while True:
            message = await self._response_queue.get()

            # 如果是结束信号，停止迭代
            if message is None:
                break

            yield message

    async def _receive_loop(self):
        """
        后台接收循环
        从 SDK 接收消息并转换格式后放入响应队列
        """
        if not self.client:
            return

        try:
            # 使用 receive_messages 获取消息流
            async for message in self.client.receive_messages():
                # 转换消息格式并放入队列
                formatted = await self._format_message(message)
                if formatted:
                    await self._response_queue.put(formatted)

                # 如果是结果消息，表示当前响应完成
                if isinstance(message, ResultMessage):
                    print(f"Agent query completed: cost=${message.total_cost_usd:.6f}, turns={message.num_turns}")

        except asyncio.CancelledError:
            # 任务被取消（正常关闭）
            print("Receive loop cancelled")
            raise

        except Exception as e:
            # 严重错误：连接中断、SDK 错误等
            print(f"Fatal error in receive loop: {e}")
            await self._response_queue.put({
                "type": "result",
                "subtype": "error",
                "error": f"Connection error: {str(e)}"
            })

    async def _format_message(self, message: Message) -> Optional[dict]:
        """
        将 SDK 消息格式转换为系统期望的格式

        Args:
            message: SDK 原始消息对象

        Returns:
            格式化后的消息字典
        """
        # 处理 AssistantMessage
        if isinstance(message, AssistantMessage):
            return {
                "type": "assistant",
                "message": {
                    "role": "assistant",
                    "content": self._extract_content(message.content),
                    "model": message.model
                }
            }

        # 处理 ResultMessage
        elif isinstance(message, ResultMessage):
            return {
                "type": "result",
                "subtype": "success" if not message.is_error else "error",
                "total_cost_usd": message.total_cost_usd,
                "duration_ms": message.duration_ms,
                "duration_api_ms": message.duration_api_ms,
                "num_turns": message.num_turns,
                "session_id": message.session_id,
            }

        return None

    def _extract_content(self, content_blocks: list[ContentBlock]) -> str | list[dict]:
        """
        从内容块中提取内容

        Args:
            content_blocks: SDK 内容块列表

        Returns:
            提取的内容（字符串或结构化列表）
        """
        if not content_blocks:
            return ""

        # 如果只有文本块，返回简单的字符串
        if len(content_blocks) == 1 and isinstance(content_blocks[0], TextBlock):
            return content_blocks[0].text

        # 否则返回结构化内容列表
        structured_content = []

        for block in content_blocks:
            if isinstance(block, TextBlock):
                structured_content.append({
                    "type": "text",
                    "text": block.text
                })

            elif isinstance(block, ToolUseBlock):
                # 工具调用块
                structured_content.append({
                    "type": "tool_use",
                    "id": block.id,
                    "name": block.name,
                    "input": block.input
                })

        return structured_content

    async def close(self) -> None:
        """
        关闭 Agent 会话
        """
        print(f"Closing AgentSession: working_dir={self.working_dir}")

        # 停止接收任务
        if self._receive_task and not self._receive_task.done():
            self._receive_task.cancel()
            try:
                await asyncio.wait_for(self._receive_task, timeout=5.0)
            except (asyncio.CancelledError, asyncio.TimeoutError):
                pass

        # 断开客户端
        if self.client:
            try:
                await self.client.disconnect()
            except Exception as e:
                print(f"Error disconnecting client: {e}")
            finally:
                self.client = None

        self._is_connected = False

        # 发送结束信号到队列
        await self._response_queue.put(None)
