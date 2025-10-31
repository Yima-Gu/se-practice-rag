# Attack Defense Bot - 软件工程探索与实践大作业

本项目是《2025软件工程探索与实践》课程的大作业，旨在构建一个基于DART大模型平台的、具备检索增强生成（RAG）能力和安全防护功能的网络安全知识问答AI助手。

## 核心功能

* **检索增强生成 (RAG)**: 调用DART平台的向量检索接口，从知识库中查找与用户问题相关的内容，并将其融入提示词，以提升回答的专业性和准确性。
* **提示词安全防护**: 内置安全检查模块，能够识别并拦截包含恶意指令（如提示词注入）的用户输入，保护大模型不被滥用。
* **模块化代码框架**: 遵循软件工程规范，将项目解耦为API客户端、数据处理、安全防护、提示词构建等多个独立模块，便于团队协作和维护。
* **主动反馈闭环**: 实现了完整的用户反馈系统，支持👍/👎评价。当用户点击👎时，系统会主动追问原因，将高质量反馈存入数据库，用于持续改进。
* **Web界面**: 提供了友好的Web界面和命令行界面（CLI），用户可以通过浏览器或命令行方便地与AI助手进行交互。

## 目录结构

```
se-practice-rag/
├── server/                   # 后端服务
│   ├── database.py          # 数据库模块（消息和反馈存储）
│   ├── main.py              # FastAPI主服务器
│   └── requirements.txt     # Python依赖
├── src/                      # 前端源代码
│   ├── components/          # React组件
│   │   └── MessageList.tsx  # 消息列表组件（含反馈按钮）
│   ├── hooks/               # React Hooks
│   │   └── useChat.ts       # 聊天和反馈逻辑Hook
│   ├── App.tsx              # 主应用组件
│   └── index.tsx            # 应用入口
├── public/                   # 静态资源
│   └── index.html           # HTML模板
├── demo.html                 # 独立演示页面
├── test_feedback.py          # 反馈功能测试脚本
├── package.json              # 前端依赖配置
├── tsconfig.json             # TypeScript配置
├── IMPLEMENTATION.md         # 实现文档
└── README.md                 # 本文件
```

## 安装与配置

**重要提示：DART大模型平台部署在内网，因此在校外访问必须首先连接VPN。**

如果使用在命令行中测试，打开VPN软件，连接成功后可以通过以下命令测试网络连通性：
```bash
# Linux / MacOS开发
curl http://10.1.0.71:8000/
```
```powershell
# Windows开发 powershell
curl http://10.1.0.71:8000/
```


1.  **克隆仓库**
    ```bash
    git clone https://github.com/Yima-Gu/se-practice-rag.git
    cd attack_defense_bot
    ```

2.  **安装依赖**
    项目使用 `requirements.txt` 管理依赖。请运行以下命令安装：
    ```bash
    # 如果使用 conda 环境，建议先创建并激活一个新的环境
    conda create -n rag python=3.10 -y
    conda activate rag
    pip install -r requirements.txt
    ```

3.  **配置环境变量 (推荐方式)**
    本项目使用 `.env` 文件来管理密钥和配置。

    a. 首先，在项目**根目录**下创建一个名为 `.env` 的文件。

    b. 然后，将以下内容复制到 `.env` 文件中，并填入你自己的配置信息：
    ```ini
    # .env
    DART_BASE_URL="http://10.1.0.220:9002/api"
    DART_API_TOKEN="<你的个人Token>"
    ```
    > **重要**: `.gitignore` 文件已配置为忽略 `.env` 文件，所以你的个人Token不会被上传到代码仓库，请放心使用。


## 如何运行

### 后端服务

确保你的终端位于项目根目录，然后运行以下命令启动后端服务：

```bash
cd server
pip install -r requirements.txt
python main.py
```

后端服务将在 http://localhost:8000 启动。访问 http://localhost:8000/docs 可查看API文档。

### 前端应用

#### 方式1: 使用React开发服务器

```bash
npm install
npm start
```

前端应用将在 http://localhost:3000 启动。

#### 方式2: 使用独立演示页面

```bash
# 在项目根目录启动简单HTTP服务器
python -m http.server 3000
```

然后在浏览器访问 http://localhost:3000/demo.html

### 测试反馈功能

运行集成测试脚本：

```bash
python test_feedback.py
```


---


## 开发与协作规范

为了保证团队高效协作和代码质量，请所有成员遵守以下规范。

#### 1\. 项目管理 (GitHub Project & Issues)

  * **所有任务皆为Issue**: 任何开发、修复、文档等工作，都必须先创建一个Issue来描述任务目标和需求。
  * **使用Project看板**: 我们使用GitHub Project的看板（Kanban）来可视化任务进度。任务生命周期如下：
      * `Backlog` (任务池): 所有已创建但未规划的Issues。
      * `To Do (This Week)` (本周计划): 每周初规划本周要完成的Issues。
      * `In Progress` (正在进行): 当你开始处理一个Issue时，将其拖入此列，并**指派给自己 (Assignee)**。
      * `In Review` (代码审查): 开发完成并发起Pull Request后，将Issue拖入此列。
      * `Done` (已完成): Pull Request被合并后，将Issue拖入此列。

#### 2\. 分支管理与命名

我们采用 `GitFlow` 的简化工作流：

  * `main`: 主分支，用于存放最稳定的、可随时提交的版本。**禁止直接向main分支推送代码**。
  * `develop`: 开发主分支，所有功能分支都从此分支创建，并最终合并回此分支。
  * **功能/修复分支**: 用于具体任务开发。

**分支命名规范**: `<类型>/<Issue编号>-<简短英文描述>`

  * **类型**:
      * `feat`: 新功能 (feature)
      * `fix`: Bug修复
      * `docs`: 文档修改
      * `refactor`: 代码重构
  * **示例**:
      * 开发7号Issue的RAG逻辑: `feat/7-implement-rag-logic`
      * 修复12号Issue的API调用Bug: `fix/12-api-client-bug`

#### 3\. 提交与合并流程 (Pull Request)

1.  **从`develop`创建分支**: 在开始新任务前，务必从最新的 `develop` 分支创建你的功能分支。
    ```bash
    git checkout develop
    git pull origin develop
    git checkout -b feat/issue号-功能描述
    ```
2.  **本地开发与提交**: 在本地进行代码编写和测试。Commit信息应清晰明了，描述本次提交的主要内容。
3.  **发起Pull Request (PR)**: 功能完成后，将你的分支推送到远程仓库，并创建一个从你的分支到 `develop` 分支的Pull Request。
4.  **代码审查 (Code Review)**: 在PR中**至少指定一名其他团队成员**作为审查者（Reviewer）。审查者负责检查代码质量、逻辑和规范。
5.  **合并与清理**: PR被批准后，将其合并到 `develop` 分支。合并后，应删除该功能分支。

## 团队成员与分工

| 姓名 | 角色 | 主要职责 |
| :--- | :--- | :--- |
| **A同学** | 组长 & 后端/API负责人 | 负责项目架构、Git管理、API封装与后端主逻辑。 |
| **B同学** | RAG & 数据处理负责人 | 负责RAG算法实现、数据处理与提示词构建。 |
| **C同学** | 安全 & 前端/测试负责人 | 负责安全防护模块、前端界面（可选）与项目测试。 |
