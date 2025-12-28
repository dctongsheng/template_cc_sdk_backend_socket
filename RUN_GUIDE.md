# Python + React 聊天应用 - 运行指南

基于 Claude Agent SDK 的全栈聊天应用，支持完整的工具调用能力。

## 目录结构

```
backend/
├── main.py                 # FastAPI + WebSocket 服务器
├── agent_client.py         # Claude Agent SDK 封装
├── session.py              # 会话管理
├── chat_store.py           # 内存存储
├── models.py               # Pydantic 数据模型
├── front/                  # 前端目录
│   ├── client/            # React 前端代码
│   │   ├── App.tsx        # 主应用组件
│   │   ├── components/    # React 组件
│   │   └── index.html     # HTML 入口
│   ├── vite.config.ts     # Vite 配置
│   ├── package.json       # Node 依赖配置
│   └── ...                # 其他前端配置文件
├── .env                    # 环境变量配置
└── pyproject.toml          # Python 依赖配置
```

## 环境要求

- Python 3.13+
- Node.js 18+ (用于 Vite 开发服务器)
- uv (Python 包管理器)

### 安装 uv

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

## 快速开始

### 1. 配置环境变量

在 `backend/.env` 文件中配置：

```bash
# Anthropic API 密钥
ANTHROPIC_API_KEY=sk-ant-xxxxx

# 可选：自定义 API 端点（例如使用代理）
# ANTHROPIC_BASE_URL=https://api.example.com

# 服务器端口
PORT=3001
```

### 2. 安装依赖

**Python 依赖**（自动安装）：
```bash
cd backend
uv sync
```

**前端依赖**（已安装）：
```bash
cd front/client
npm install
```

### 3. 启动服务

#### 方法一：分别启动（推荐用于开发）

**启动后端**：
```bash
cd backend
uv run uvicorn main:app --reload --host 0.0.0.0 --port 3001
```

**启动前端**（新终端窗口）：
```bash
cd backend/front
npx vite --port 5175
```

#### 方法二：同时启动（使用脚本）

在 `backend/` 目录下创建启动脚本 `start.sh`：

```bash
#!/bin/bash

# 启动后端
uv run uvicorn main:app --reload --host 0.0.0.0 --port 3001 &
BACKEND_PID=$!

# 启动前端
cd front && npx vite --port 5175 &
FRONTEND_PID=$!

echo "后端 PID: $BACKEND_PID"
echo "前端 PID: $FRONTEND_PID"
echo "按 Ctrl+C 停止所有服务"

# 等待信号
wait
```

运行：
```bash
chmod +x start.sh
./start.sh
```

## 访问应用

- **前端地址**: http://localhost:5175
- **后端 API 文档**: http://localhost:3001/docs
- **WebSocket 端点**: `ws://localhost:3001/ws`

## API 端点

### REST API

| 方法 | 端点 | 描述 |
|------|------|------|
| GET | `/api/chats` | 获取所有聊天 |
| POST | `/api/chats` | 创建新聊天 |
| GET | `/api/chats/{id}` | 获取单个聊天 |
| DELETE | `/api/chats/{id}` | 删除聊天 |
| GET | `/api/chats/{id}/messages` | 获取聊天消息 |

### WebSocket 消息格式

#### 客户端 → 服务器

**订阅聊天**：
```json
{
  "type": "subscribe",
  "chatId": "uuid"
}
```

**发送消息**：
```json
{
  "type": "chat",
  "content": "用户消息内容",
  "chatId": "uuid"
}
```

#### 服务器 → 客户端

**连接成功**：
```json
{
  "type": "connected",
  "message": "Connected to chat server"
}
```

**历史消息**：
```json
{
  "type": "history",
  "messages": [...],
  "chatId": "uuid"
}
```

**用户消息**：
```json
{
  "type": "user_message",
  "content": "用户消息内容",
  "chatId": "uuid"
}
```

**AI 回复**：
```json
{
  "type": "assistant_message",
  "content": "AI 回复内容",
  "chatId": "uuid"
}
```

**工具调用**：
```json
{
  "type": "tool_use",
  "toolName": "Read",
  "toolId": "toolu_xxx",
  "toolInput": {"file_path": "agent_client.py"},
  "chatId": "uuid"
}
```

**处理结果**：
```json
{
  "type": "result",
  "subtype": "success",
  "total_cost_usd": 0.001234,
  "duration_ms": 1500,
  "num_turns": 2
}
```

## 使用 Apipost 测试 WebSocket

### 1. 连接 WebSocket

```
ws://localhost:3001/ws
```

### 2. 创建聊天（REST API）

```bash
curl -X POST http://localhost:3001/api/chats \
  -H "Content-Type: application/json" \
  -d '{}'
```

返回：
```json
{
  "id": "22ad05f8-51e1-4ea1-95e4-a2d1a8e7490a",
  "title": "New Chat"
}
```

### 3. 订阅聊天

```json
{
  "type": "subscribe",
  "chatId": "22ad05f8-51e1-4ea1-95e4-a2d1a8e7490a"
}
```

### 4. 发送消息

```json
{
  "type": "chat",
  "content": "你好",
  "chatId": "22ad05f8-51e1-4ea1-95e4-a2d1a8e7490a"
}
```

## Agent 工具支持

当前启用的工具：

| 工具名 | 功能 | 示例 |
|--------|------|------|
| **Read** | 读取文件 | "读取 agent_client.py 文件" |
| **Write** | 写入文件 | "创建一个新文件 hello.txt" |
| **Edit** | 编辑文件 | "在 main.py 第 10 行添加注释" |
| **MultiEdit** | 批量编辑 | "同时修改多个文件" |
| **Bash** | 执行命令 | "列出当前目录文件" |
| **Grep** | 搜索文本 | "搜索所有包含 'AgentSession' 的文件" |
| **Glob** | 文件匹配 | "查找所有 .py 文件" |
| **WebSearch** | 网络搜索 | "搜索 Python 相关信息" |
| **WebFetch** | 获取网页 | "获取某个网页的内容" |
| **ToplevelAgent** | 子 Agent | 复杂任务的多级处理 |

## 常见问题

### 问题 1：端口被占用

**症状**：
```
OSError: [Errno 48] Address already in use
```

**解决**：
```bash
# 查找占用端口的进程
lsof -ti:3001 | xargs kill -9
lsof -ti:5175 | xargs kill -9
```

### 问题 2：依赖安装失败

**症状**：
```
ModuleNotFoundError: No module named 'xxx'
```

**解决**：
```bash
cd backend
uv sync
```

### 问题 3：前端无法连接后端

**症状**：
浏览器控制台显示 "WebSocket connection failed"

**检查**：
1. 后端是否正在运行：`lsof -ti:3001`
2. 端口是否正确：默认 3001
3. CORS 配置：检查 `main.py` 中的 CORS 设置

### 问题 4：Agent 无响应

**症状**：发送消息后没有回复

**检查**：
1. API 密钥是否正确：查看 `.env` 文件
2. 后端日志：`tail -f /tmp/claude/tasks/*.output`
3. 网络连接：确认能访问 Anthropic API

### 问题 5：工具调用失败

**症状**：Agent 不执行工具

**可能原因**：
- 权限模式设置：检查 `permission_mode="acceptEdits"`
- 工作目录：确认 `cwd` 设置正确
- CLI 未安装：SDK 会自动下载 Claude Code CLI

## 开发模式

### 后端自动重载

使用 `--reload` 参数启动后端：
```bash
uv run uvicorn main:app --reload --host 0.0.0.0 --port 3001
```

修改代码后会自动重启服务器。

### 前端热更新

Vite 默认支持热更新，修改前端代码后会自动刷新浏览器。

## 生产部署

### 构建前端

```bash
cd front/client
npm run build
```

构建产物在 `front/dist/` 目录。

### 使用 Docker

创建 `Dockerfile`：

```dockerfile
FROM python:3.13-slim

WORKDIR /app

# 安装 uv
RUN curl -LsSf https://astral.sh/uv/install.sh | sh

# 复制依赖文件
COPY pyproject.toml .
COPY .venv/ .venv/

# 复制应用代码
COPY *.py .

# 复制前端构建产物
COPY front/dist/ ./front/dist/

# 暴露端口
EXPOSE 3001

# 启动服务
CMD ["uv", "run", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "3001"]
```

构建镜像：
```bash
docker build -t claude-chat-app .
```

运行容器：
```bash
docker run -p 3001:3001 --env-file .env claude-chat-app
```

## 监控和日志

### 查看后端日志

```bash
# 实时监控
tail -f /tmp/claude/tasks/bbbd523.output

# 查看最近 50 行
tail -50 /tmp/claude/tasks/bbbd523.output

# 搜索错误
grep -i "error" /tmp/claude/tasks/bbbd523.output
```

### 日志内容

- `AgentSession connected` - Agent 会话建立
- `Sending message to Agent` - 发送消息到 Agent
- `Agent query completed` - Agent 处理完成（包含成本和时间）
- `WebSocket client connected/disconnected` - 客户端连接状态

## 技术栈

### 后端
- **FastAPI** - 现代 Web 框架
- **Uvicorn** - ASGI 服务器
- **Claude Agent SDK** - AI Agent 开发工具包
- **Pydantic** - 数据验证

### 前端
- **React 18** - UI 框架
- **Vite** - 构建工具
- **Tailwind CSS** - 样式框架
- **react-use-websocket** - WebSocket Hook

## 性能优化

### 1. 连接池管理

每个聊天会话维护一个长连接 Agent，避免重复创建。

### 2. 异步处理

所有 I/O 操作使用 `async/await`，提高并发性能。

### 3. 消息队列

使用 `asyncio.Queue` 实现生产者-消费者模式，解耦消息接收和处理。

### 4. 资源清理

确保正确关闭 Agent 会话和 WebSocket 连接，避免资源泄漏。

## 安全建议

1. **环境变量**：不要将 `.env` 文件提交到版本控制
2. **API 密钥**：定期轮换 API 密钥
3. **CORS**：生产环境限制允许的源
4. **速率限制**：添加 API 速率限制防止滥用
5. **输入验证**：所有用户输入都经过 Pydantic 验证

## 相关文档

- [Claude Agent SDK 文档](https://platform.claude.com/docs/en/agent-sdk/overview)
- [FastAPI 文档](https://fastapi.tiangolo.com/)
- [React 文档](https://react.dev/)
- [Vite 文档](https://vitejs.dev/)

## 许可证

MIT License
