# Python 后端 - Claude Chat 应用

这是基于 Python 重写的 Claude Chat 后端，使用 FastAPI + WebSocket + Claude Agent SDK。

## 项目结构

```
backend/
├── main.py                 # FastAPI + WebSocket 服务器
├── models.py               # Pydantic 数据模型
├── chat_store.py           # 内存数据存储
├── agent_client.py         # Claude Agent SDK 封装
├── session.py              # 会话管理
├── .env.example            # 环境变量示例
├── pyproject.toml          # uv 项目配置
└── README.md               # 本文件
```

## 核心功能

### REST API

- `GET /api/chats` - 获取所有聊天
- `POST /api/chats` - 创建新聊天
- `GET /api/chats/{id}` - 获取单个聊天
- `DELETE /api/chats/{id}` - 删除聊天
- `GET /api/chats/{id}/messages` - 获取聊天消息

### WebSocket

- `/ws` - WebSocket 端点
  - 支持消息类型：`subscribe`, `chat`
  - 实时双向通信

## 安装和运行

### 1. 安装依赖

```bash
cd backend
uv sync
```

### 2. 配置环境变量

复制 `.env.example` 为 `.env`：

```bash
cp .env.example .env
```

编辑 `.env` 文件，添加你的 Anthropic API Key：

```
ANTHROPIC_API_KEY=sk-ant-your-key-here
PORT=3001
```

### 3. 运行服务器

```bash
uv run main.py
```

或者使用 uvicorn：

```bash
uv run uvicorn main:app --host 0.0.0.0 --port 3001
```

服务器将在 http://localhost:3001 启动。

## 技术栈

- **FastAPI**: 现代、快速的 Python Web 框架
- **WebSocket**: 实时双向通信
- **Claude Agent SDK**: Anthropic 官方 Agent SDK
- **Pydantic**: 数据验证和序列化
- **uv**: 快速的 Python 包管理器

## 与 Node.js 版本的映射

| Node.js | Python | 说明 |
|---------|--------|------|
| `types.ts` | `models.py` | 数据模型定义 |
| `chat-store.ts` | `chat_store.py` | 内存存储 |
| `ai-client.ts` | `agent_client.py` | Agent SDK 封装 |
| `session.ts` | `session.py` | 会话管理 |
| `server.ts` | `main.py` | 服务器入口 |

## 注意事项

### Claude Agent SDK 适配

Python 版本的 Claude Agent SDK API 可能与 TypeScript 版本不同。`agent_client.py` 中的实现需要根据实际的 SDK API 进行调整。

关键部分：
- `query()` 函数的调用方式
- 异步迭代器的实现
- 消息格式的处理

如果遇到 API 不兼容问题，请参考：
- 官方 Python SDK 文档：https://github.com/anthropics/claude-agent-sdk-python
- 官方示例：https://github.com/anthropics/claude-agent-sdk-demos

### 前端集成

本 Python 后端保持了与 Node.js 版本相同的：
- REST API 端点
- WebSocket 消息格式

因此可以直接使用官方的 React 前端，只需修改 WebSocket 连接地址。

## 开发和调试

### 查看日志

服务器运行时会输出关键日志：
- WebSocket 客户端连接/断开
- 聊天订阅
- 错误信息

### 测试 API

可以使用 `curl` 或 Postman 测试 REST API：

```bash
# 创建聊天
curl -X POST http://localhost:3001/api/chats \
  -H "Content-Type: application/json" \
  -d '{"title": "Test Chat"}'

# 获取所有聊天
curl http://localhost:3001/api/chats

# 删除聊天
curl -X DELETE http://localhost:3001/api/chats/{chat_id}
```

## 下一步

1. 测试 Python 后端 + React 前端的集成
2. 根据实际 SDK API 调整 `agent_client.py`
3. 添加持久化存储（SQLite/PostgreSQL）
4. 添加用户认证
5. 优化错误处理和日志

## 学习资源

- [Claude Agent SDK (Python) 学习指南](https://redreamality.com/blog/claude-agent-sdk-python-/)
- [Building agents with the Claude Agent SDK](https://www.anthropic.com/engineering/building-agents-with-the-claude-agent-sdk)
- 官方文档：https://platform.claude.com/docs/en/agent-sdk/overview
