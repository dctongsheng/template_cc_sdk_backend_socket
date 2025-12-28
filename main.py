"""
FastAPI + WebSocket 服务器
对应 Node.js 版本的 server.ts

提供 REST API 和 WebSocket 端点
"""
import os
import json
from typing import Dict
from pathlib import Path
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from dotenv import load_dotenv

from chat_store import chat_store
from session import Session
from models import Chat, ChatMessage


# 加载环境变量
load_dotenv()

# 创建 FastAPI 应用
app = FastAPI(title="Claude Chat Backend")

# 获取当前文件所在目录
BASE_DIR = Path(__file__).parent

# 挂载静态文件目录（用于 JS/CSS 等资源）
if (BASE_DIR / "front" / "client").exists():
    app.mount("/client", StaticFiles(directory=str(BASE_DIR / "front" / "client")), name="client")

# CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Session 管理
sessions: Dict[str, Session] = {}


def get_or_create_session(chat_id: str) -> Session:
    """获取或创建 Session"""
    if chat_id not in sessions:
        sessions[chat_id] = Session(chat_id)
    return sessions[chat_id]


# Pydantic 模型用于请求体

class CreateChatRequest(BaseModel):
    title: str | None = None


# ==================== 静态文件服务 ====================

@app.get("/")
async def read_root():
    """服务 index.html"""
    index_path = BASE_DIR / "front" / "client" / "index.html"
    if index_path.exists():
        return FileResponse(index_path)
    return {"message": "Claude Chat Backend API"}


# ==================== REST API 端点 ====================

@app.get("/api/chats")
async def get_all_chats():
    """获取所有聊天"""
    chats = chat_store.get_all_chats()
    return chats


@app.post("/api/chats", status_code=201)
async def create_chat(request: CreateChatRequest):
    """创建新聊天"""
    chat = chat_store.create_chat(request.title)
    return chat


@app.get("/api/chats/{chat_id}")
async def get_chat(chat_id: str):
    """获取单个聊天"""
    chat = chat_store.get_chat(chat_id)
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    return chat


@app.delete("/api/chats/{chat_id}")
async def delete_chat(chat_id: str):
    """删除聊天"""
    deleted = chat_store.delete_chat(chat_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Chat not found")

    # 关闭并清理 Session
    if chat_id in sessions:
        await sessions[chat_id].close()
        del sessions[chat_id]

    return {"success": True}


@app.get("/api/chats/{chat_id}/messages")
async def get_chat_messages(chat_id: str):
    """获取聊天消息"""
    messages = chat_store.get_messages(chat_id)
    return messages


# ==================== WebSocket 端点 ====================

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket 连接端点"""
    await websocket.accept()
    print("WebSocket client connected")

    # 发送连接成功消息
    await websocket.send_json({
        "type": "connected",
        "message": "Connected to chat server"
    })

    try:
        while True:
            # 接收消息
            data = await websocket.receive_text()
            message = json.loads(data)

            msg_type = message.get("type")

            if msg_type == "subscribe":
                # 订阅聊天
                chat_id = message.get("chatId")
                session = get_or_create_session(chat_id)
                session.subscribe(websocket)
                print(f"Client subscribed to chat {chat_id}")

                # 发送历史消息（转换为字典）
                messages = chat_store.get_messages(chat_id)
                messages_dict = [msg if isinstance(msg, dict) else msg.model_dump() for msg in messages]
                await websocket.send_json({
                    "type": "history",
                    "messages": messages_dict,
                    "chatId": chat_id
                })

            elif msg_type == "chat":
                # 发送消息
                chat_id = message.get("chatId")
                content = message.get("content")
                session = get_or_create_session(chat_id)
                session.subscribe(websocket)
                await session.send_message(content)

            else:
                print(f"Unknown message type: {msg_type}")

    except WebSocketDisconnect:
        print("WebSocket client disconnected")
        # 从所有会话中取消订阅
        for session in sessions.values():
            session.unsubscribe(websocket)

    except Exception as e:
        print(f"Error handling WebSocket message: {e}")
        # 不尝试发送错误消息，因为连接可能已经关闭
        pass


# ==================== 主函数 ====================

if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", 3001))
    print(f"Starting server on port {port}")
    print(f"WebSocket endpoint available at ws://localhost:{port}/ws")

    uvicorn.run(app, host="0.0.0.0", port=port)
