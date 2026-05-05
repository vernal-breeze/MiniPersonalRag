# MiniRAG 运行原理详解

> 基于当前项目实际代码，逐层拆解每个文件的作用和运行流程。

---

## 一、项目是什么

MiniRAG 是一个**个人知识库问答系统**。你把文档（TXT/MD/PDF/Word）放进 `knowledge_base/` 文件夹，系统会将文档内容"理解"并存储。当你提问时，系统从文档中找到最相关的段落，交给 AI 大模型生成回答。

核心思想：**不在 AI 中训练你的数据，而是每次提问时从你的文档中检索相关内容，让 AI 基于这些内容回答。**

---

## 二、完整目录结构

```
minirag/
├── main.py                          # CLI 命令行入口
├── config.yaml                      # 全局配置文件
├── requirements.txt                 # Python 依赖清单
│
├── rag/                             # RAG 数据处理层
│   ├── __init__.py
│   ├── loader.py                    # 文档解析 + 文本切分
│   ├── vectorstore.py               # 向量化 + 向量数据库
│   ├── engine.py                    # RAG 核心：检索 + 生成
│   └── prompts.py                   # Prompt 模板
│
├── backend/                         # 后端层（FastAPI）
│   ├── __init__.py
│   ├── main.py                      # FastAPI 入口 + 依赖初始化
│   ├── models.py                    # 请求/响应数据模型
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── sessions.py              # 会话管理 API
│   │   └── chat.py                  # 聊天 API
│   └── services/
│       ├── __init__.py
│       └── session_service.py       # 会话持久化（JSON 文件）
│
├── frontend/                        # 前端层（React + TypeScript + Vite）
│   ├── package.json
│   ├── vite.config.ts               # Vite 构建配置 + 开发代理
│   ├── tsconfig.json
│   ├── index.html                   # HTML 入口（PWA 配置）
│   ├── public/
│   │   ├── manifest.json            # PWA 应用清单
│   │   ├── sw.js                    # Service Worker 离线缓存
│   │   ├── icon-192.png             # APP 图标
│   │   └── icon-512.png
│   └── src/
│       ├── main.tsx                 # React 挂载入口
│       ├── App.tsx                  # 根组件（页面切换逻辑）
│       ├── index.css                # 全局样式（响应式）
│       ├── types/index.ts           # TypeScript 类型定义
│       ├── api/index.ts             # API 客户端（fetch 封装）
│       └── components/
│           ├── SessionPage.tsx      # 会话列表页
│           ├── ChatPage.tsx         # 对话页
│           └── MessageBubble.tsx    # 消息气泡组件
│
├── knowledge_base/                  # 用户知识库文档（你放文件的地方）
├── chroma_db/                       # 向量数据库（自动生成）
├── data/                            # 会话存储（自动生成）
│   └── sessions.json
└── exports/                         # 导出目录（自动生成）
```

---

## 三、运行流程（从零开始）

### 第 1 步：安装依赖

```bash
pip3 install -r requirements.txt
```

安装的内容：

| 包 | 作用 |
|---|---|
| `openai` | 调用 LLM 大模型（支持 OpenAI 兼容接口） |
| `chromadb` | 向量数据库，存储文档的向量索引 |
| `sentence-transformers` | 本地 Embedding 模型，把文本转成数字向量 |
| `PyMuPDF` | 解析 PDF 文件 |
| `python-docx` | 解析 Word 文件 |
| `pyyaml` | 读取 YAML 配置文件 |
| `fastapi` | Web 后端框架 |
| `uvicorn` | ASGI 服务器，运行 FastAPI |

### 第 2 步：配置

编辑 `config.yaml`：

```yaml
llm:
  api_key: "你的API密钥"           # DeepSeek / OpenAI / 其他兼容接口
  base_url: "https://api.deepseek.com"
  model: "deepseek-v4-pro"

embedding:
  provider: "local"               # 使用本地模型（免费）
  model_name: "BAAI/bge-m3"       # 中文 Embedding 模型
```

### 第 3 步：构建知识库

```bash
python3 main.py --build
```

这一步做了什么？下面详细拆解。

### 第 4 步：启动 Web 服务

```bash
# 开发模式（前后端分别启动）
cd frontend && npm run dev          # 前端 http://localhost:3000
uvicorn backend.main:app --reload --port 8080  # 后端 http://localhost:8080

# 生产模式（构建后只需一个服务）
cd frontend && npm run build
uvicorn backend.main:app --host 0.0.0.0 --port 8080  # http://localhost:8080
```

### 第 5 步：使用

浏览器打开 `http://localhost:8080`，新建会话，输入问题即可。

---

## 四、`python3 main.py --build` 详细流程

这一步把你的文档变成可检索的向量索引。

```
main.py --build
  │
  ▼
  ① 读取 config.yaml
     获取知识库目录路径、文本块大小等配置
  │
  ▼
  ② DocumentLoader.load_directory("knowledge_base/")
     │
     ├── 扫描目录下所有文件
     ├── 过滤出支持的格式：.txt .md .pdf .docx
     └── 逐个文件解析：
         │
         ├── .txt / .md → _load_text()
         │   按 utf-8 → gbk → gb2312 → latin-1 顺序尝试解码
         │
         ├── .pdf → _load_pdf()
         │   用 PyMuPDF 逐页提取文字
         │
         └── .docx → _load_docx()
             用 python-docx 提取段落文字
  │
  ▼
  ③ _split_text() 文本切分
     │
     ├── 按空行（\n\n）分割成段落
     ├── 逐段累积，达到 500 字符时切为一个块
     ├── 相邻块保留 100 字符重叠（保证上下文连贯）
     └── 超长段落强制切分
     │
     结果：100 个文档 → 可能变成 2000 个文本块
  │
  ▼
  ④ VectorStore.build_index(documents)
     │
     ├── 清除旧索引（如果存在）
     ├── 每 100 个文本块为一批
     ├── EmbeddingProvider.embed_texts()
     │   │
     │   ├── 首次运行：从 hf-mirror.com 下载 bge-m3 模型（约 1.2GB）
     │   ├── 加载模型到内存
     │   └── 把每个文本块转成一个 1024 维的数字向量
     │       例如："正官是阴阳相制而成" → [0.023, -0.045, 0.078, ...]
     │
     └── 存入 ChromaDB
         ├── 文本内容
         ├── 向量
         ├── 元数据（来源文件名、页码）
         └── 唯一 ID
  │
  ▼
  ⑤ 完成！chroma_db/ 目录下生成向量索引文件
```

**关键概念**：Embedding（向量化）是把文字变成数字，语义相近的文字在数字空间中距离也相近。例如"正官"和"官星"的向量距离很近，而"正官"和"苹果"的向量距离很远。

---

## 五、用户提问时的完整流程

```
用户在网页输入："什么是正官？"
  │
  ▼
① 前端 ChatPage.tsx
   ├── 用户点击发送
   ├── 乐观更新：立即在界面上显示用户消息
   └── 调用 API：POST /api/chat {session_id, question}
  │
  ▼
② 后端 chat.py 路由
   ├── 从 SessionStore 获取会话
   ├── 把用户消息存入会话历史
   ├── 构建历史上下文（最近 20 条消息）
   └── 调用 RAGEngine.query_with_history()
  │
  ▼
③ RAG 检索（rag/engine.py）
   │
   ├── VectorStore.search("什么是正官？")
   │   │
   │   ├── EmbeddingProvider.embed_query("什么是正官？")
   │   │   把问题转成向量：[0.031, -0.052, ...]
   │   │
   │   └── ChromaDB.query()
   │       在所有文档向量中，找到距离最近的 3 个
   │       返回 3 段最相关的文档内容
   │
   ├── 组装 Prompt
   │   │
   │   └── 发送给 LLM 的完整消息：
   │       [
   │         {role: "system", content: "你是知识库问答助手..."},
   │         {role: "user", content: "上一轮问题..."},  ← 历史对话
   │         {role: "assistant", content: "上一轮回答..."},
   │         {role: "user", content: "参考文档：\n[来源1: 子平真诠]\n正官代表...\n---\n用户问题：什么是正官？"}
   │       ]
   │
   └── OpenAI API 调用
       ├── 把组装好的消息发给 DeepSeek API
       └── 返回 AI 生成的回答
  │
  ▼
④ 后端保存结果
   ├── 把 AI 回复存入会话历史
   ├── SessionStore.save() → 写入 data/sessions.json
   └── 返回 {answer, sources, session}
  │
  ▼
⑤ 前端显示
   ├── MessageBubble 组件渲染 AI 回复
   ├── react-markdown 把 Markdown 转成 HTML
   └── 显示参考来源列表
```

---

## 六、每个文件的职责

### 6.1 `config.yaml` — 全局配置

所有可调参数集中在一个文件中：

| 配置项 | 含义 | 默认值 |
|--------|------|--------|
| `llm.api_key` | LLM API 密钥 | 必填 |
| `llm.base_url` | API 地址 | DeepSeek |
| `llm.model` | 模型名称 | deepseek-v4-pro |
| `embedding.provider` | Embedding 类型 | local（本地免费） |
| `embedding.model_name` | Embedding 模型 | BAAI/bge-m3 |
| `knowledge_base.directory` | 文档目录 | ./knowledge_base |
| `knowledge_base.chunk_size` | 文本块大小 | 500 字符 |
| `knowledge_base.chunk_overlap` | 块间重叠 | 100 字符 |
| `retrieval.top_k` | 检索数量 | 3 |
| `chroma.persist_directory` | 向量库路径 | ./chroma_db |

### 6.2 `main.py` — CLI 入口

提供三个命令：

```bash
python3 main.py --build              # 构建知识库索引
python3 main.py --query "你的问题"     # 命令行单次提问
python3 main.py --chat                # 命令行交互式问答
```

启动时读取 `config.yaml`，根据参数调用不同功能。

### 6.3 `rag/loader.py` — 文档解析

**输入**：文件路径
**输出**：`Document` 对象列表（每个包含文本内容、来源文件名、页码）

关键设计：
- **多编码兼容**：`utf-8 → gbk → gb2312 → latin-1` 依次尝试，解决中文编码问题
- **段落感知切分**：优先按空行分割，保持段落完整
- **重叠切分**：相邻块保留 100 字符重叠，避免上下文断裂

### 6.4 `rag/vectorstore.py` — 向量存储

两个类：

| 类 | 职责 |
|---|---|
| `EmbeddingProvider` | 文本 ↔ 向量转换。支持 local（sentence-transformers）和 openai 两种模式 |
| `VectorStore` | ChromaDB 操作。build_index（建索引）、search（检索） |

关键设计：
- **HuggingFace 镜像**：`hf-mirror.com` 解决国内下载慢的问题
- **余弦相似度**：`hnsw:space: cosine`，适合文本语义匹配
- **批量处理**：每 100 个文本块为一批，避免内存溢出

### 6.5 `rag/engine.py` — RAG 核心

**输入**：用户问题 + 历史对话
**输出**：AI 回答 + 参考来源

两个方法：
- `query()`：单轮问答（CLI 用）
- `query_with_history()`：多轮对话（Web 用），携带最近 20 条历史

流程：检索 → 组装 Prompt → 调用 LLM → 返回结果

### 6.6 `rag/prompts.py` — Prompt 模板

两段固定文本：

- `SYSTEM_PROMPT`：定义 AI 角色（知识库助手）和行为规则（只用 Markdown、禁止 HTML）
- `RAG_PROMPT_TEMPLATE`：用户消息模板，把检索到的文档内容和用户问题拼接在一起

### 6.7 `backend/main.py` — FastAPI 入口

**启动时执行**：

```
config.yaml → SessionStore → VectorStore → RAGEngine
```

这四个对象作为模块级单例，全局只创建一次。

**功能**：
- 注册路由（sessions、chat）
- 添加 CORS 中间件（允许手机跨域访问）
- 生产模式下托管前端构建产物（`frontend/dist/`）

### 6.8 `backend/routers/sessions.py` — 会话 API

| 方法 | 路径 | 功能 |
|------|------|------|
| GET | `/api/sessions` | 获取所有会话 |
| POST | `/api/sessions` | 创建会话 |
| GET | `/api/sessions/{id}` | 获取单个会话详情 |
| DELETE | `/api/sessions/{id}` | 删除会话 |
| PUT | `/api/sessions/{id}/rename` | 重命名会话 |
| GET | `/api/sessions/{id}/export` | 导出为 Markdown 文件 |

### 6.9 `backend/routers/chat.py` — 聊天 API

| 方法 | 路径 | 功能 |
|------|------|------|
| POST | `/api/chat` | 发送消息，返回 AI 回答 |

请求体：`{session_id: string, question: string}`
响应体：`{answer: string, sources: Source[], session: Session}`

### 6.10 `backend/services/session_service.py` — 会话持久化

数据结构：

```
Session
├── id: 8位随机ID
├── title: 会话标题
├── created_at / updated_at: 时间戳
└── messages: Message[]
    ├── role: "user" | "assistant"
    ├── content: 消息内容
    ├── sources: 参考来源列表
    └── timestamp: 时间戳
```

存储位置：`data/sessions.json`（每次操作后自动保存）

### 6.11 `frontend/src/App.tsx` — 根组件

**响应式布局逻辑**：

```
window.innerWidth < 768px（手机）？
  ├── 是 → 两页切换模式（会话页 / 对话页）
  └── 否 → 左右并排模式（侧边栏 + 聊天区）
```

监听 `window.resize` 事件，窗口大小变化时自动切换。

### 6.12 `frontend/src/api/index.ts` — API 客户端

封装所有后端 API 调用，统一处理错误：

```typescript
request<T>(url, options) → Promise<T>
  ├── fetch(BASE_URL + url, options)
  ├── 响应非 200 → 抛出错误
  └── 响应 200 → 返回 JSON
```

### 6.13 `frontend/src/components/ChatPage.tsx` — 对话页

关键设计：
- **乐观更新**：发送消息后立即在界面显示，不等服务器响应
- **键盘处理**：Enter 发送，Shift+Enter 换行
- **发送后收起键盘**：`textareaRef.current.blur()` 避免布局错乱
- **visualViewport 监听**：键盘收起后自动滚到底部

### 6.14 `frontend/src/components/MessageBubble.tsx` — 消息气泡

- 用户消息：纯文本显示（`white-space: pre-wrap`）
- AI 回复：用 `react-markdown` 渲染 Markdown（标题、列表、加粗、代码块等）
- 参考来源：显示为列表，标注文件名和页码

---

## 七、数据存储位置

| 数据 | 位置 | 格式 | 说明 |
|------|------|------|------|
| 配置 | `config.yaml` | YAML | API 密钥、模型参数等 |
| 知识库文档 | `knowledge_base/` | 原始文件 | 你手动放入 |
| 向量索引 | `chroma_db/` | SQLite | 自动生成，首次构建后永久缓存 |
| 会话历史 | `data/sessions.json` | JSON | 自动生成，每次对话后更新 |
| 导出文件 | `exports/` | Markdown | 手动导出时生成 |
| 前端构建产物 | `frontend/dist/` | HTML/JS/CSS | `npm run build` 后生成 |

---

## 八、网络请求汇总

开发模式下，Vite 把 `/api` 请求代理到后端 8080 端口：

```
前端 (localhost:3000)  →  Vite 代理  →  后端 (localhost:8080)

GET  /api/sessions              → 获取会话列表
POST /api/sessions              → 创建会话
GET  /api/sessions/{id}          → 获取会话详情
DELETE /api/sessions/{id}       → 删除会话
PUT  /api/sessions/{id}/rename  → 重命名
GET  /api/sessions/{id}/export  → 导出 Markdown
POST /api/chat                  → 发送消息
```

生产模式下，FastAPI 直接托管前端，只有一个端口 8080。

---

## 九、手机访问方式

```bash
# 1. 查看电脑 IP
ipconfig getifaddr en0    # macOS
# 输出例如：192.168.1.100

# 2. 启动时绑定所有网卡
uvicorn backend.main:app --host 0.0.0.0 --port 8080

# 3. 手机浏览器打开
http://192.168.1.100:8080

# 4. 添加到主屏幕（PWA）
Safari → 分享 → 添加到主屏幕
Chrome → 菜单 → 添加到主屏幕
```

---

## 十、常见问题

| 问题 | 原因 | 解决 |
|------|------|------|
| 首次启动很慢 | 下载 bge-m3 模型（1.2GB） | 等待下载完成，后续启动很快 |
| 500 错误 | HuggingFace 被墙 | 已配置 hf-mirror.com 镜像 |
| 回答不准确 | 检索到的文档不相关 | 增大 `retrieval.top_k` 或优化文档质量 |
| 手机无法访问 | 后端没绑定 0.0.0.0 | 加 `--host 0.0.0.0` 参数 |
| 端口被占用 | macOS AirPlay 占用 5000 端口 | 改用 8080 端口 |
| 中文乱码 | 文件编码不是 UTF-8 | 已支持 GBK/GB2312 自动识别 |
