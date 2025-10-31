# Active Feedback Loop Implementation

## 功能说明

本实现为RAG智能问答助手添加了主动反馈闭环功能，包含以下特性：

### 后端功能
1. **数据库表设计** (`server/database.py`)
   - `messages` 表：存储所有聊天消息（用户和AI）
   - `feedback` 表：存储用户反馈（👍/👎）和详细评价

2. **API接口** (`server/main.py`)
   - `POST /api/chat`: 发送消息并获取AI回复
   - `POST /api/feedback`: 提交反馈
   - `GET /api/messages`: 获取聊天历史
   - `GET /api/feedback/{message_id}`: 获取特定消息的反馈

3. **主动追问机制**
   - 当用户点击👎时，系统自动生成追问消息
   - 追问消息会作为新的assistant消息存入数据库
   - 前端自动显示追问消息

### 前端功能
1. **消息列表组件** (`src/components/MessageList.tsx`)
   - 显示用户和AI消息
   - 为AI消息添加👍/👎按钮
   - 按钮点击后禁用，防止重复提交

2. **聊天Hook** (`src/hooks/useChat.ts`)
   - 管理消息状态
   - 处理发送消息逻辑
   - 处理反馈提交逻辑
   - 自动显示后端返回的追问消息

## 快速开始

### 后端启动

```bash
cd server
pip install -r requirements.txt
python main.py
```

后端服务将在 http://localhost:8000 启动

### 前端启动

```bash
npm install
npm start
```

前端应用将在 http://localhost:3000 启动

## API文档

访问 http://localhost:8000/docs 查看完整的API文档（FastAPI自动生成）

## 数据库

使用SQLite数据库，文件名为 `chatbot.db`，自动创建在项目根目录。

### 数据库表结构

#### messages表
- `id`: 消息ID（主键）
- `role`: 角色（user/assistant）
- `content`: 消息内容
- `timestamp`: 时间戳
- `session_id`: 会话ID（可选）

#### feedback表
- `id`: 反馈ID（主键）
- `message_id`: 关联的消息ID（外键）
- `rating`: 评级（thumbs_up/thumbs_down）
- `user_feedback`: 用户详细反馈（可选）
- `timestamp`: 时间戳

## 使用流程

1. 用户在前端输入问题
2. 系统调用后端API获取AI回复
3. AI回复显示在界面上，并显示👍/👎按钮
4. 用户点击👍或👎：
   - 反馈存入数据库
   - 如果是👎，系统自动生成追问消息
   - 追问消息作为新的assistant消息显示在界面上
5. 用户可以继续回答追问，提供更详细的反馈

## 扩展说明

当前实现使用模拟的answer_agent函数。在实际生产环境中，需要：

1. 集成DART API调用
2. 实现真实的RAG检索逻辑
3. 添加用户认证和会话管理
4. 添加更详细的错误处理
5. 优化UI/UX设计
