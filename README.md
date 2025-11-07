# Attack Defense Bot - 软件工程探索与实践大作业

本项目是《2025软件工程探索与实践》课程的大作业，旨在构建一个基于DART大模型平台的、具备检索增强生成（RAG）能力和安全防护功能的网络安全知识问答AI助手。当前版本已经引入多智能体编排，将安全守护、检索、推理分层实现。

## 核心功能

* **检索增强生成 (RAG)**: 调用DART平台的向量检索接口，从知识库中查找与用户问题相关的内容，并将其融入提示词，以提升回答的专业性和准确性。
* **提示词安全防护**: 内置安全检查模块，能够识别并拦截包含恶意指令（如提示词注入）的用户输入，保护大模型不被滥用。
* **多智能体编排**: 新增安全、检索、回答三个智能体与主控调度器，串联完整的安全审查 -> 检索 -> CoT 推理流程，后端仅需调用单一入口。
* **深度思考展示**: 前端支持 DeepSeek 风格的“深度思考”模式，先呈现模型的思维链（思考步骤），再给出结合对话上下文的最终答案，提高透明度与可解释性。
* **模块化代码框架**: 遵循软件工程规范，将项目解耦为API客户端、数据处理、安全防护、提示词构建等多个独立模块，便于团队协作和维护。


本项目已从一个命令行工具重构为一个全栈Web应用，包含三个核心部分：

  * **`frontend/`**: 一个Vite + React + TypeScript项目，作为用户交互的图形界面。
  * **`server/`**: 一个FastAPI Python后端，负责暴露REST API，处理业务逻辑和持久化聊天记录。
  * **`attack_defense_bot/`**: 核心的Python包，封装了所有与DART平台交互的RAG和安全逻辑（如`api_client`, `guard`等）。

## 目录结构

```
se-practice-rag/
├── attack_defense_bot/   # 核心RAG与安全逻辑包
│   ├── __init__.py
│   ├── api_client.py
│   ├── config.py
│   ├── data_processor.py
│   ├── guard.py
│   ├── main.py            # CLI 演示入口，现已调用 orchestrator
│   ├── prompt_builder.py  # CoT 模板构建器
│   ├── answer_agent.py    # 思考智能体
│   ├── retrieval_agent.py # 数据库检索智能体
│   ├── security_agent.py  # 安全检查智能体
│   └── orchestrator.py    # 主控智能体，对外统一入口
├── frontend/             # 前端Vite + React应用
│   ├── src/
│   ├── package.json
│   └── .env
├── server/               # 后端FastAPI服务
│   ├── __init__.py
│   ├── main.py
│   ├── database.py
│   ├── api_models.py
│   └── requirements.txt
├── .env                  # 后端服务的环境变量
├── .gitignore
└── README.md
```

## 本地开发快速启动

本指南将指导您在本地同时运行后端API服务和前端Web界面。

**前提条件:**

1.  已连接VPN（用于访问DART内网平台）。
2.  已安装 `git` 和 `conda` / `python 3.10+`。
3.  已安装 `node.js` (v18+)。

### 步骤 1: 克隆仓库并安装依赖

```bash
# 1. 克隆仓库
git clone https://github.com/Yima-Gu/se-practice-rag.git
cd se-practice-rag

# 2. (可选) 创建并激活Conda环境
conda create -n rag python=3.10 -y
conda activate rag

# 3. 安装后端核心逻辑依赖
pip install -r attack_defense_bot/requirements.txt

# 4. 安装后端API服务依赖
pip install -r server/requirements.txt

# 5. 安装前端依赖
cd frontend
npm install
cd ..
```

### 步骤 2: 配置环境变量

本项目需要两个`.env`文件。

**a. 后端配置 (在项目根目录创建 `.env`):**

```ini
# .env (位于 se-practice-rag/.env)
# DART平台配置
BASE_URL="http://10.1.0.220:9002/api"
DART_API_TOKEN="<你的个人Token或token_common>"
DART_DB_TOKEN="token_common"
DART_DB_NAME="common_dataset"

# 后端服务配置 (用于CORS)
CORS_ALLOW_ORIGINS="http://localhost:5173" # 允许前端开发服务器访问
```

**b. 前端配置 (在 `frontend/` 目录创建 `.env`):**

```ini
# frontend/.env
# VITE_API_BASE_URL 必须指向你本地运行的后端服务
VITE_API_BASE_URL="http://localhost:8000"
```

> **重要**: `.gitignore` 文件已配置为忽略 `.env` 文件，所以你的个人Token不会被上传到代码仓库，请放心使用。

### 步骤 3: 运行后端 (API 服务)

**打开第一个终端**，确保您位于项目根目录 (`se-practice-rag/`)。

```bash
# (如果使用Conda) 激活环境
conda activate rag

# 启动FastAPI服务
# --reload 会在代码变更时自动重启
uvicorn server.main:app --reload --port 8000
```

服务启动后，您应该能看到 `Uvicorn running on http://127.0.0.1:8000`。后端现在正在监听8000端口。

### 步骤 4: 运行前端 (Web 界面)

**打开第二个终端**，进入 `frontend` 目录。

```bash
cd frontend
npm run dev
```

服务启动后，它会显示一个本地地址，通常是 `http://localhost:5173`。

### 步骤 5: 访问应用

打开您的本地浏览器，访问前端显示的地址（例如 `http://localhost:5173`）。

您现在应该能看到前端界面，并且可以与后端服务（目前返回假数据）进行交互了。

## 自动化测试与 CI 工作流

为了保证代码质量与可维护性，仓库已经配置了本地测试工具与 GitHub Actions 持续集成流水线。

### 本地运行代码风格检查与单元测试

1. 安装依赖：

  ```bash
  pip install -r attack_defense_bot/requirements.txt -r server/requirements.txt pytest ruff
  ```

2. 执行 Python 端静态检查与单元测试：

  ```bash
  ruff check attack_defense_bot server tests
  pytest
  ```

  其中 `tests/` 目录包含了针对 FastAPI 接口的基础单元测试，内部通过 stub 的方式隔离对真实 RAG 流程的调用。根目录的 `test_api.py` 保留为可选的人工集成脚本，会在 Pytest 中自动跳过。

3. 前端构建验证：

  ```bash
  cd frontend
  npm ci
  npm run build
  ```

### GitHub Actions 自动化流程

仓库下的 `.github/workflows/ci.yml` 定义了默认 CI 工作流，触发条件如下：

- 向 `main`、`develop`、`feat/*`、`fix/*` 等分支 push 代码。
- 针对 `main` 或 `develop` 发起 Pull Request。

流水线包含两个作业：

1. **python-tests**：在 Ubuntu 环境安装依赖，运行 `ruff check` 和 `pytest`。所有 Python 检查通过后才会继续执行前端构建。
2. **frontend-build**：安装 Node.js 依赖并执行 `npm run build`，验证前端在默认配置下能够正常产出静态资源。

若需要在企业/学校自建的 GitLab 或其他平台复用该流程，可直接迁移脚本并根据平台语法调整触发条件与缓存配置。

## Docker 一键部署

如果希望在同一台服务器上快速启动前后端服务，可直接使用仓库根目录提供的 `docker-compose.yml`。

### 1. 准备环境变量

与本地开发一致，确保在仓库根目录放置 `.env` 文件，用于后端访问 DART 平台与配置 CORS：

```ini
# .env
BASE_URL="http://10.1.0.220:9002/api"
DART_API_TOKEN="<你的Token>"
DART_DB_TOKEN="token_common"
DART_DB_NAME="common_dataset"

# 允许来自前端容器 (http://localhost:8080) 的跨域请求
CORS_ALLOW_ORIGINS="http://localhost:8080"
```

前端容器会将所有 `/api/*` 请求转发到后端，因此无需单独为前端准备 `.env`。

### 2. 构建并启动容器

在项目根目录执行：

```bash
docker compose up --build -d
```

该命令会：

- 构建 FastAPI 后端镜像，并在容器内运行 `uvicorn`（端口映射 `8000:8000`）。
- 构建前端静态资源，并由 Nginx 提供服务，同时将 `/api` 反向代理到后端（端口映射 `8080:80`）。

首次运行会在宿主机的 `server/data/` 下生成 `app.db`，借助 Compose 的卷挂载可持久化聊天与反馈记录。

### 3. 访问与管理

- 前端地址：http://localhost:8080
- 后端健康检查：http://localhost:8000/docs 或 http://localhost:8000/api/chats

查看运行状态或停止服务：

```bash
docker compose ps
docker compose logs -f backend
docker compose logs -f frontend
docker compose down
```

如需自定义前端访问域名或端口，可修改 `docker-compose.yml` 中的端口映射；若后端部署在内网而前端需要外部访问，请在 `docker/frontend/nginx.conf` 中调整反向代理目标地址。

## (可选) 运行命令行演示工具

如果您想不启动Web服务，单独测试核心的 `attack_defense_bot` 包，可以运行命令行入口。该入口已经升级为调用多智能体工作流：

```bash
# 确保在根目录并已激活环境
python -m attack_defense_bot.main
```

## 前端 Web 界面

本项目包含一个位于 `frontend/` 目录下的 Vite + React + TypeScript 前端项目，用于提供图形化的安全问答体验。

前端页面包含：

  * 左侧对话历史栏，可创建/切换会话并查看最近一轮消息摘要。
  * 右侧主聊窗，展示问答内容、命中的检索片段、守卫触发信息。
  * 底部输入区支持 temperature、topK、maxTokens 等高级参数调整。

## 多智能体工作流总览

最新版本对 `attack_defense_bot/` 进行了重构，以落地「输入检查 -> 检索 -> 思考 -> 输出」的多智能体架构（对应上方蓝图示意图）。整体流程如下：

1. **安全检查智能体 (`security_agent.py`)**: 调用原有 `guard.validate_user_input`，判断是否命中黑名单关键词，并返回结构化的安全结果。
2. **数据库检索智能体 (`retrieval_agent.py`)**: 读取 `config.py` 中的数据库配置，使用 `api_client.search_documents` 搜索相关上下文，然后通过 `data_processor.extract_context` 提取文本片段。
3. **思考智能体 (`answer_agent.py`)**: 基于 `prompt_builder.build_cot_prompt` 构造 Chain-of-Thought 模板，将检索到的上下文传给大模型接口 `api_client.get_dialogue` 生成最终回答。
4. **主智能体 (`orchestrator.py`)**: 串联以上模块，对外提供 `run_agent_workflow` 这一入口函数，封装安全结果、检索列表与最终回答。

后端 `server/main.py` 的 `/api/chat` 路由如今只需调用 `run_agent_workflow`，即可得到标准化的答案、检索与安全反馈；CLI 入口 `attack_defense_bot/main.py` 亦复用该流程。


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
| 大模型对话 | `POST /api/dialogue` | `get_dialogue(user_input, custom_prompt, temperature, max_tokens)` | CLI/后端通过 CoT 模板调用该接口。 |

> **提示**: 使用共享数据库 token (`token_common`) 时，只能对 `common_dataset` 做检索和查阅，无法上传或删除文件；如需完整权限，请改用个人 token 并创建自有数据库，并在 `.env` 中同时更新 `DART_API_TOKEN` 与 `DART_DB_TOKEN`。


## 加载私有安全知识库

在 `processed_corpus/` 目录下，我们已经整理了一份脱敏后的网络安全专业语料库，并给出了 `ready_for_embedding/corpus_chunks_filtered.jsonl` 形式的切片文本。要让 RAG 系统查询这套私有知识库，可按以下流程操作：

1. **准备环境变量**：确保根目录 `.env` 中配置了具备写权限的个人 `TOKEN`/`DB_TOKEN`，并在运行脚本前激活虚拟环境（`pip install -r attack_defense_bot/requirements.txt` 已安装所需依赖）。
2. **创建数据库并上传语料**：执行脚本
  ```bash
  python scripts/upload_processed_corpus.py --db-name security_expert_corpus
  ```
  * 脚本会在 DART 上检测是否已存在同名数据库，若没有则自动创建（默认使用 `cosine` 度量）。
  * 随后批量读取 `processed_corpus/ready_for_embedding/corpus_chunks_filtered.jsonl`，将每个语料切片连同分类标签、IOC 等元数据上传至该数据库。
  * 可通过 `--corpus-path` 指定自定义 JSONL 文件，或使用 `--batch-size` 调整单次上传的文档数量。
3. **切换后端使用新库**：在 `.env` 或环境变量中设置 `DB_NAME="security_expert_corpus"`，并重启后端（`uvicorn server.main:app --reload`）。若仍希望同时查询课程提供的公共知识库，可额外配置 `FALLBACK_DB_NAME="common_dataset"` 与 `FALLBACK_DB_TOKEN="token_common"`，系统会优先返回私库结果，若不足再补充公共库的片段。
4. **校验结果**：
  * 使用 `python -m attack_defense_bot.main` 发起测试问题，确认检索片段来自新的分类目录（如 APT/MC 等）。
  * 或运行 `python test_api.py` 中的检索逻辑，将 `db_name` 替换为新库，核对返回的文件片段和元数据是否符合预期。

> 若需更新语料，可重复执行脚本；如需避免重复数据，先在 DART 控制台删除旧文件或创建新数据库名称。


## 双库检索策略

为兼顾课程公共知识库与自建私库，检索智能体会按照如下顺序工作：

1. 使用 `DB_NAME`+`DB_TOKEN` 指定的数据库（推荐填入私有库 `security_expert_corpus`）查询 `top_k` 条上下文。
2. 若结果不足 `top_k` 或需要补充背景信息，则继续使用 `FALLBACK_DB_NAME`+`FALLBACK_DB_TOKEN`（默认可填 `common_dataset` / `token_common`）检索并补充剩余的上下文。
3. 输出的上下文前会附带 `[库名]` 标签，便于在前端区分来源；若不需要标签，可在 `.env` 中设置 `DB_LABEL` 或 `FALLBACK_DB_LABEL` 为空字符串覆盖默认值。

通过上述机制，可以一边维护高质量的私有语料，一边保留公共语料作为兜底，既保证回答专业性，又不会丢失课程自带的基础知识。


## 语料格式与扩充流程

为了让后续同学能够持续补充专业语料，请遵循下述规范：

### JSONL 切片格式

上传脚本默认读取 `processed_corpus/ready_for_embedding/corpus_chunks_filtered.jsonl`，该文件每行均为合法 JSON 对象，至少包含以下字段：

```json
{
  "id": "apt-001__Question__0",
  "text": "逐条说明 SOC 指挥官需要采取的行动……",
  "metadata": {
    "source_file": "APT/apt-001-olympic-destroyer.yaml",
    "doc_id": "apt-001",
    "category": "高级持续性威胁",
    "field_origin": "Question",
    "chunk_index": 0,
    "created_at": "2025-07-31",
    "contributors": ["ZacharyRiser"],
    "iocs": {
      "email": ["security@nctc.go.kr"],
      "sha256": ["a1b2c3…"],
      "ipv4": [],
      "url": ["www.pyeongchang-travel.co.kr"]
    }
  }
}
```

- `text`：模型可直接检索的段落或问答片段（已完成切分与脱敏）。
- `metadata`：附加标签，便于后续精细检索或调试；字段可按需扩展。
- `chunk_index`、`field_origin` 用于记录每段文本在原始文档中的来源，可在前端展示或用于溯源。

该结构完全符合 RAG 语料要求：上传时会以 `text` 字段作为向量化内容，`metadata` 会保留在 Milvus 中供过滤、展示使用。

### 增量采集指引

1. **撰写案例**：在 `processed_corpus/redacted_raw_corpus/` 下，以 YAML 编写新的红蓝对抗/安全事件案例，字段参考现有文件（`ID`、`Category`、`Question`、`Response`、`Log_Sample` 等）。
2. **脱敏与分片**：整理完成后，将 YAML 转换/追加到 `ready_for_embedding/corpus_chunks_filtered.jsonl`。可参考现有转换脚本或在 Notebook 中手动处理，确保每个切片都生成独立的 JSON 行。
3. **本地验收**：打开 JSONL，检查中文未乱码，缺失字段使用空数组/空字符串填充，必要时补充 `metadata` 信息。
4. **上传数据库**：执行 `python -m scripts.upload_processed_corpus --db-name security_expert_corpus`，遇到断点可使用 `--skip`、`--batch-size` 等参数继续上传。
5. **检索验证**：运行 CLI (`python -m attack_defense_bot.main`) 或前端输入与新案例相关的问题，确认返回上下文前缀含 `[security_expert_corpus]` 并出现新增内容。

按照以上流程即可快速迭代语料库，模型会即时利用新增文本参与检索与回答。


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
