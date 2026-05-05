# MiniRAG

一个简洁的个人知识库问答系统，支持文档检索 + AI 生成回答。

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.8+-blue.svg)
![React](https://img.shields.io/badge/react-18-blue.svg)

## 功能特点

- 📚 **多格式文档支持**：TXT、Markdown、PDF、Word
- 🔍 **语义检索**：基于向量相似度的文档检索
- 💬 **多轮对话**：支持上下文记忆
- 📱 **响应式设计**：手机、平板、电脑自适应
- 🌐 **PWA 支持**：可添加到主屏幕，像原生 APP 一样使用
- 💾 **本地存储**：会话历史保存在本地 JSON 文件
- 🔒 **隐私保护**：文档不上传云端，完全本地处理

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | React 18 + TypeScript + Vite |
| 后端 | FastAPI + Python 3.8+ |
| 向量数据库 | ChromaDB |
| Embedding | BAAI/bge-m3（中文优化） |
| LLM | OpenAI 兼容 API（DeepSeek / OpenAI 等） |

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt

cd frontend
npm install
cd ..
```

### 2. 配置

```bash
cp config_example.yaml config.yaml
```

编辑 `config.yaml` 填入你的 API 密钥：

```yaml
llm:
  api_key: "your-api-key-here"  # 替换为你的密钥
  base_url: "https://api.deepseek.com"
  model: "deepseek-v4-pro"

embedding:
  provider: "local"
  model_name: "BAAI/bge-m3"
```

> ⚠️ `config.yaml` 包含敏感信息，已加入 `.gitignore`，不会上传到 GitHub。

### 3. 准备知识库

把你的文档放入 `knowledge_base/` 文件夹：

```
knowledge_base/
├── 文档1.txt
├── 文档2.md
├── 资料.pdf
└── 笔记.docx
```

### 4. 构建索引

```bash
python main.py --build
```

首次运行会自动下载 Embedding 模型（约 1.2GB）。

### 5. 启动服务

```bash
# 开发模式（前后端分别启动）
cd frontend && npm run dev
uvicorn backend.main:app --reload --port 8080

# 生产模式
npm run build
uvicorn backend.main:app --host 0.0.0.0 --port 8080
```

浏览器打开 http://localhost:8080

## 手机访问

确保手机和电脑在同一 WiFi：

```bash
# 查看电脑 IP
ipconfig getifaddr en0  # macOS

# 启动时绑定所有网卡
uvicorn backend.main:app --host 0.0.0.0 --port 8080
```

手机浏览器访问 `http://电脑IP:8080`，可添加到主屏幕作为 PWA 使用。

## 项目结构

```
minirag/
├── main.py                 # CLI 入口
├── config.yaml            # 配置文件
├── requirements.txt       # Python 依赖
│
├── rag/                   # RAG 核心
│   ├── loader.py          # 文档解析
│   ├── vectorstore.py     # 向量存储
│   ├── engine.py          # 检索 + 生成
│   └── prompts.py         # Prompt 模板
│
├── backend/               # FastAPI 后端
│   ├── main.py            # 入口
│   ├── routers/           # API 路由
│   └── services/          # 业务逻辑
│
├── frontend/              # React 前端
│   ├── src/
│   │   ├── components/    # 页面组件
│   │   ├── api/           # API 客户端
│   │   └── types/         # TypeScript 类型
│   └── public/            # PWA 资源
│
└── knowledge_base/        # 知识库文档（用户放入）
```

## 工作原理

1. **文档解析**：读取多种格式，按段落切分为文本块
2. **向量化**：用 Embedding 模型将文本转为数字向量
3. **索引存储**：存入 ChromaDB，建立语义索引
4. **检索问答**：用户提问时，检索最相关的文档片段，交给 LLM 生成回答

详细原理见 [HOW_IT_WORKS.md](./HOW_IT_WORKS.md)

## 命令行使用

```bash
# 构建知识库索引
python main.py --build

# 单次提问
python main.py --query "什么是正官？"

# 交互式问答
python main.py --chat
```

## 配置说明

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `llm.api_key` | LLM API 密钥 | - |
| `llm.base_url` | API 基础地址 | DeepSeek |
| `llm.model` | 模型名称 | deepseek-v4-pro |
| `embedding.provider` | Embedding 类型 | local |
| `knowledge_base.chunk_size` | 文本块大小 | 500 |
| `retrieval.top_k` | 检索数量 | 3 |

## 注意事项

- 首次构建需要下载模型，请保持网络畅通
- API 密钥保存在 `config.yaml`，请勿上传到公开仓库
- 知识库文档和会话数据保存在本地，不上传云端

## License

MIT
