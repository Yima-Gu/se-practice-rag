# Attack Defense Bot - 软件工程探索与实践大作业

本项目是《2025软件工程探索与实践》课程的大作业，旨在构建一个基于DART大模型平台的、具备检索增强生成（RAG）能力和安全防护功能的网络安全知识问答AI助手。

## 核心功能

* **检索增强生成 (RAG)**: 调用DART平台的向量检索接口，从知识库中查找与用户问题相关的内容，并将其融入提示词，以提升回答的专业性和准确性。
* **提示词安全防护**: 内置安全检查模块，能够识别并拦截包含恶意指令（如提示词注入）的用户输入，保护大模型不被滥用。
* **模块化代码框架**: 遵循软件工程规范，将项目解耦为API客户端、数据处理、安全防护、提示词构建等多个独立模块，便于团队协作和维护。
* **命令行交互**: 提供一个简单易用的命令行界面（CLI），用户可以方便地与AI助手进行连续对话。

## 目录结构

```
attack_defense_bot/
├── __init__.py         # 包初始化文件
├── main.py             # 主程序入口，串联整体流程
├── config.py           # 配置文件，用于存放API地址和Token
├── api_client.py       # 封装对DART平台所有API的调用
├── guard.py            # 安全防护模块，检测恶意输入
├── data_processor.py   # RAG数据处理模块，提炼检索上下文
├── prompt_builder.py   # RAG提示词构建模块
└── requirements.txt    # 项目Python依赖列表
```

## 安装与配置

**重要提示：DART大模型平台部署在内网，因此在校外访问必须首先连接VPN。**

如果使用在命令行中测试，打开VPN软件，连接成功后可以通过以下命令测试网络连通性：

```bash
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
    BASE_URL="http://10.1.0.220:9002/api"
    DART_API_TOKEN="<你的个人Token或token_common>"
    DART_DB_TOKEN="token_common"
    DART_DB_NAME="common_dataset"
    ```
    > **重要**: `.gitignore` 文件已配置为忽略 `.env` 文件，所以你的个人Token不会被上传到代码仓库，请放心使用。

    默认情况下，项目会使用课程提供的共享只读数据库：

    * **URL 前缀**: `http://10.1.0.220:9002/`
    * **数据库名称**: `common_dataset`
    * **共享 Token**: `token_common`（仅具备只读权限）

    在 `.env` 中可以同时配置两个 token：

    * `DART_API_TOKEN`：与对话接口交互时使用，建议填入个人 token，以便调用大模型。
    * `DART_DB_TOKEN`：访问向量数据库时使用，若只需查询公共库可填写 `token_common`，若访问私人库请填写与该库绑定的 token。

    如果你要操作自己的数据库（创建库、上传文件等），请将 `DART_API_TOKEN` 设置为个人 Token，并把 `DART_DB_NAME` 改为自己创建的库名。


## 如何运行

确保你的终端位于项目根目录（即 `attack_defense_bot` 文件夹的上一级），然后运行以下命令启动程序：

```bash
python -m attack_defense_bot.main
```
程序启动后，你就可以在命令行中输入问题与AI助手进行交互了。输入 exit 并回车即可退出程序。

## 前端 Web 界面

`feat/03-frontend` 分支新增了一个位于 `frontend/` 目录下的 Vite + React + TypeScript 前端项目，用于提供图形化的安全问答体验：

1. 安装依赖
    ```bash
    cd frontend
    npm install
    ```
2. 配置前端环境变量，在 `frontend/.env` 中指定后端服务地址（默认为 `http://localhost:8000`）：
    ```bash
    VITE_API_BASE_URL="http://10.1.0.220:9002"
    ```
3. 启动开发服务器（默认端口 5173）：
    ```bash
    npm run dev
    ```

前端页面包含：

* 左侧对话历史栏，可创建/切换会话并查看最近一轮消息摘要；
* 右侧主聊窗，展示问答内容、命中的检索片段、守卫触发信息；
* 底部输入区支持 temperature、topK、maxTokens 等高级参数调整。

前端默认以 `credentials: include` 携带 cookie，可与后端登录态或 API 网关集成。若需跨域访问，请在后端开启相应的 CORS 白名单。

---

## DART API 快速参考

项目中的 `attack_defense_bot/api_client.py` 对以下接口做了轻量封装，便于在 Notebook 或脚本中直接调用。

| 功能 | HTTP 方法 & 路径 | 对应函数 | 说明 |
| :--- | :--- | :--- | :--- |
| 查看数据库列表 | `GET /api/databases` | `list_databases()` | 传入 token 后返回当前可访问的数据库。 |
| 创建数据库 | `POST /api/databases` | `create_database(name, metric_type)` | 后端会自动加上 `student_<姓名拼音>_` 前缀。 |
| 上传文件 | `POST /api/databases/:database_name/files` | `upload_files(files, db_name)` | `files` 是包含 `file` 文本和 `metadata` 的字典列表。 |
| 查询文件 | `GET /api/databases/:database_name/files` | `list_files(db_name, offset, limit)` | 支持设置分页参数。 |
| 删除文件 | `DELETE /api/databases/:database_name/files/:file_id` | `delete_file(file_id, db_name)` | 只能删除自己库中的文件。 |
| 相似检索 | `POST /api/databases/:database_name/search` | `search_documents(query, db_name, top_k, metric_type, score_threshold, expr)` | 返回与查询最相似的文本片段。 |
| 大模型对话 | `POST /api/dialogue` | `get_dialogue(user_input, custom_prompt, temperature, max_tokens)` | `custom_prompt` 可放置安全规则或系统指令。 |

> **提示**: 使用共享数据库 token (`token_common`) 时，只能对 `common_dataset` 做检索和查阅，无法上传或删除文件；如需完整权限，请改用个人 token 并创建自有数据库，并在 `.env` 中同时更新 `DART_API_TOKEN` 与 `DART_DB_TOKEN`。


## 部署建议

* **后端封装**：推荐在现有 Python 模块外新增一个 FastAPI/Flask 服务，暴露 `/api/chat`、`/api/chats` 等 REST 接口，内部直接复用 `guard`, `data_processor`, `prompt_builder` 与 `api_client`，同时统一返回结构化 JSON（包含 messages、retrievals、guard 状态）。
* **环境隔离**：后端使用 `uvicorn`/`gunicorn` 部署于内网或 VPN 环境，配置 `.env` 注入 `BASE_URL`、`TOKEN`、`DB_TOKEN` 等敏感信息；生产环境可将密钥托管于 Vault/K8s Secret。
* **前端托管**：使用 `npm run build` 生成 `frontend/dist`，可部署在 Nginx、Vercel、OSS 静态托管或学校内网 Web 服务器，并通过反向代理将 `/api` 指向后端服务。
* **安全防护**：为前后端通信启用 HTTPS（或校内 VPN），接口层面增加限流与鉴权；在前端对敏感回显进行提示，后端记录守卫命中的操作日志，便于审计。
* **持续集成**：配置 GitHub Actions 或学校提供的 CI，自动执行 Python 单元测试与前端构建，确保依赖可用、打包无误；部署阶段可通过容器镜像统一交付。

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
