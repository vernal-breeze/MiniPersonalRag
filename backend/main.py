"""
MiniRAG 后端入口

FastAPI 应用初始化、路由注册、静态文件托管
"""

import yaml
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from rag.vectorstore import VectorStore
from rag.engine import RAGEngine
from backend.services.session_service import SessionStore
from backend.routers import sessions, chat

app = FastAPI(title="MiniRAG API")

# 允许手机/其他设备跨域访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# 初始化核心组件（模块级单例）
# ============================================================

def load_config():
    config_path = Path(__file__).parent.parent / "config.yaml"
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

config = load_config()

store = SessionStore()

vectorstore = VectorStore(
    config=config["chroma"],
    embedding_config=config["embedding"],
)

llm_config = dict(config["llm"])
llm_config["top_k"] = config.get("retrieval", {}).get("top_k", 3)

rag_engine = RAGEngine(
    llm_config=llm_config,
    vectorstore=vectorstore,
    store=store,
)


# ============================================================
# 路由注册
# ============================================================

app.include_router(sessions.router)
app.include_router(chat.router)


# ============================================================
# 前端静态文件托管（生产模式）
# ============================================================

frontend_dist = Path(__file__).parent.parent / "frontend" / "dist"
if frontend_dist.exists():
    app.mount("/assets", StaticFiles(directory=str(frontend_dist / "assets")), name="assets")

    @app.get("/{full_path:path}")
    def serve_frontend(full_path: str):
        file = frontend_dist / full_path
        if file.exists() and file.is_file():
            return FileResponse(str(file))
        return FileResponse(str(frontend_dist / "index.html"))
