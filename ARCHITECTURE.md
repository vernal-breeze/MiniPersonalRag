# MiniRAG 项目架构文档

> 基于当前实际代码，精确到根目录。

---

## 1. 项目定位

个人知识库问答系统。用户上传文档，系统将其向量化存储，用户提问时检索相关内容，交给 LLM 生成回答。

---

## 2. 技术栈

| 层 | 技术 | 版本 |
|---|---|---|
| 前端 | React 18（CDN，无构建） | 18.x |
| 后端 | FastAPI | ≥0.100.0 |
| ASGI 服务器 | Uvicorn | ≥0.23.0 |
| 向量数据库 | ChromaDB | ≥0.4.0 |
| Embedding | sentence-transformers（BAAI/bge-m3） | ≥2.2.0 |
| LLM | OpenAI 兼容 API（用户提供） | ≥1.0.0 |
| 文档解析 | PyMuPDF + python-docx | - |
| 配置 | YAML | ≥6.0 |

---

## 3. 目录结构

```
minirag/                          # 项目根目录
├── api.py                        # [后端] FastAPI 入口，路由定义，依赖初始化
├── document_loader.py            # [后端] 文档解析层：加载 TXT/MD/PDF/DOCX，文本切分
├── vectorstore.py                # [后端] 向量存储层：Embedding + ChromaDB 读写
├── rag_engine.py                 # [后端] RAG 核心层：检索 + Prompt 组装 + LLM 调用
├── session_store.py              # [后端] 会话持久层：JSON 文件 CRUD
├── main.py                       # [CLI] 命令行入口（--build / --query / --chat）
├── config.yaml                   # [配置] 所有配置项集中管理
├── requirements.txt              # [配置] Python 依赖清单
│
├── static/                       # [前端] React 单页应用
│   └── index.html                #        React 18 CDN + Babel，全部组件内联
│
├── knowledge_base/               # [数据] 用户知识库文档（运行时放入）
│   ├── *.txt                     #        纯文本（支持 UTF-8/GBK/GB2312）
│   ├── *.md                      #        Markdown
│   ├── *.pdf                     #        PDF
│   └── *.docx                    #        Word
│
├── chroma_db/                    # [数据] ChromaDB 持久化（自动生成）
│   └── chroma.sqlite3            #        向量索引数据
│
├── data/                         # [数据] 会话存储（自动生成）
│   └── sessions.json             #        所有会话和消息历史
│
└── exports/                      # [数据] 导出目录（自动生成）
    └── *.md                      #        导出的会话 Markdown 文件
```

---

## 4. 分层架构

```
┌─────────────────────────────────────────────────────────┐
│                    前端层 (static/index.html)             │
│  React 18 · CDN 加载 · 无需构建                           │
│  组件: App → Sidebar + ChatArea → MessageBubble          │
├─────────────────────────────────────────────────────────┤
│                    接口层 (api.py)                        │
│  FastAPI · Pydantic 请求校验 · RESTful API               │
│  GET/POST/PUT/DELETE /api/sessions/*                     │
│  POST /api/chat                                          │
├─────────────────────────────────────────────────────────┤
│                    业务层 (rag_engine.py)                 │
│  RAGEngine · 检索 + Prompt 组装 + LLM 调用               │
│  方法: query() / query_with_history()                    │
├──────────┬──────────────────────────────────────────────┤
│  向量层   │              会话层                           │
│ (vector- │             (session_                         │
│  store)  │              store)                            │
│          │                                               │
│ Embedding│  SessionStore                                 │
│ Provider │  ├─ create_session()                          │
│ + ChromaDB│ ├─ get/delete/rename_session()               │
│          │  ├─ export_session()                          │
│          │  └─ save() → data/sessions.json               │
├──────────┴──────────────────────────────────────────────┤
│                    解析层 (document_loader.py)            │
│  DocumentLoader · 多格式解析 · 文本切分                   │
│  支持: TXT(Multi-Encoding) / MD / PDF / DOCX            │
├─────────────────────────────────────────────────────────┤
│                    存储层                                 │
│  ChromaDB (chroma_db/) · JSON (data/sessions.json)       │
│  文件系统 (knowledge_base/) · 配置 (config.yaml)         │
└─────────────────────────────────────────────────────────┘
```

---

## 5. 模块职责

### 5.1 api.py — 接口层

**职责**：HTTP 路由定义、请求校验、依赖初始化、调用业务层。

**启动时初始化**：
```
config.yaml → SessionStore → VectorStore → RAGEngine
```

**路由表**：

| 方法 | 路径 | 功能 | 请求体 |
|------|------|------|--------|
| GET | `/` | 返回前端页面 | - |
| GET | `/api/sessions` | 获取所有会话 | - |
| POST | `/api/sessions` | 创建会话 | `{title: str}` |
| GET | `/api/sessions/{id}` | 获取单个会话 | - |
| DELETE | `/api/sessions/{id}` | 删除会话 | - |
| PUT | `/api/sessions/{id}/rename` | 重命名 | `{title: str}` |
| GET | `/api/sessions/{id}/export` | 导出 Markdown | - |
| POST | `/api/chat` | 发送消息 | `{session_id, question}` |

**Pydantic 模型**：`CreateSessionRequest`、`RenameRequest`、`ChatRequest`

### 5.2 rag_engine.py — RAG 核心层

**职责**：检索相关文档 → 组装 Prompt → 调用 LLM → 返回结果。

**类**：`RAGEngine`

| 方法 | 说明 |
|------|------|
| `query(question)` | 单轮问答（CLI 用） |
| `query_with_history(question, history)` | 多轮对话（Web 用），携带最近 20 条历史 |
| `chat_loop()` | CLI 交互循环 |

**Prompt 结构**：
```
[SYSTEM] 系统提示（角色定义 + 回答规则）
[HISTORY] 历史对话（最近 10 轮，多轮时）
[USER] 参考文档 + 用户问题
```

**依赖**：`VectorStore`（检索）、`OpenAI`（LLM 调用）

### 5.3 vectorstore.py — 向量层

**职责**：文本向量化、向量存储、相似度检索。

**类**：

| 类 | 职责 |
|---|---|
| `EmbeddingProvider` | Embedding 模型管理，支持 local（sentence-transformers）和 openai 两种模式 |
| `VectorStore` | ChromaDB 操作：build_index（建索引）、search（检索） |

**关键配置**：
- 默认模型：`BAAI/bge-m3`（中文优化，支持文言文）
- HuggingFace 镜像：`hf-mirror.com`（国内加速）
- 相似度算法：余弦相似度
- 检索数量：top_k（默认 3）

### 5.4 document_loader.py — 解析层

**职责**：加载文件 → 解析内容 → 切分文本块。

**类**：

| 类 | 职责 |
|---|---|
| `Document` | 数据类：content + source + page |
| `DocumentLoader` | 多格式加载器 |

**编码兼容**：`utf-8` → `gbk` → `gb2312` → `latin-1` 依次尝试

**切分策略**：
1. 按段落（`\n\n`）分割
2. 逐段累积，达到 `chunk_size`（默认 500 字符）时切分
3. 相邻块保留 `chunk_overlap`（默认 100 字符）重叠
4. 单段超长时强制切分

### 5.5 session_store.py — 会话持久层

**职责**：会话 CRUD、消息管理、JSON 持久化、Markdown 导出。

**类**：

| 类 | 职责 |
|---|---|
| `Message` | 数据类：role + content + sources + timestamp |
| `Session` | 数据类：id + title + messages + 时间戳 |
| `SessionStore` | 存储管理：CRUD + save + export |

**存储位置**：`data/sessions.json`

### 5.6 static/index.html — 前端层

**职责**：React 单页应用，全部代码内联在一个 HTML 文件中。

**React 组件树**：
```
App
├── Sidebar                    # 侧边栏：会话列表 + 新建按钮
│   └── SessionItem            # 单个会话卡片 + 操作按钮
│       └── Modal              # 重命名/删除确认弹窗
└── ChatArea                   # 聊天区
    ├── MessageBubble          # 消息气泡（用户/助手/错误）
    └── Modal                  # （复用）
```

**状态管理**：React Hooks（useState / useEffect / useRef / useCallback）

**API 调用**：fetch + async/await，封装为 apiGet / apiPost / apiPut / apiDelete

**特性**：
- 无会话时自动创建
- 乐观更新（用户消息立即显示）
- 加载状态指示
- 错误提示
- Markdown 简单渲染（代码块、加粗、换行）

---

## 6. 数据流

### 6.1 构建知识库（CLI）

```
main.py --build
  → DocumentLoader.load_directory("knowledge_base/")
    → _load_text / _load_pdf / _load_docx（多格式解析）
    → _split_text（文本切分）
  → VectorStore.build_index(documents)
    → EmbeddingProvider.embed_texts（向量化）
    → ChromaDB.add（持久化到 chroma_db/）
```

### 6.2 用户提问（Web）

```
前端 sendMessage()
  → POST /api/chat {session_id, question}
    → SessionStore.get_session()（获取会话）
    → Session.add_message("user", question)（记录用户消息）
    → RAGEngine.query_with_history(question, history)
      → VectorStore.search(question)（向量检索 top-3）
      → 组装 Prompt（系统提示 + 历史 + 检索上下文 + 问题）
      → OpenAI.chat.completions.create()（LLM 生成）
    → Session.add_message("assistant", answer, sources)（记录回复）
    → SessionStore.save()（持久化到 JSON）
  ← 返回 {answer, sources, session}
前端 appendMessage()（更新 UI）
```

---

## 7. 配置项（config.yaml）

```yaml
llm:                    # LLM API 配置
  api_key               # API Key（用户提供）
  base_url              # API 地址（支持兼容接口）
  model                 # 模型名称
  temperature           # 生成温度
  max_tokens            # 最大 token 数

embedding:              # Embedding 模型配置
  provider              # "local" 或 "openai"
  model_name            # 模型名称（默认 BAAI/bge-m3）

knowledge_base:         # 知识库配置
  directory             # 文档目录路径
  chunk_size            # 文本块最大字符数
  chunk_overlap         # 相邻块重叠字符数

retrieval:              # 检索配置
  top_k                 # 检索返回数量

chroma:                 # 向量数据库配置
  persist_directory     # 持久化目录
  collection_name       # 集合名称
```

---

## 8. 启动方式

```bash
# 安装依赖
pip3 install -r requirements.txt

# 构建知识库索引（首次或文档更新后）
python3 main.py --build

# 启动 Web 服务
python3 -m uvicorn api:app --reload --port 8080

# 访问
# http://localhost:8080
# API 文档: http://localhost:8080/docs
```
