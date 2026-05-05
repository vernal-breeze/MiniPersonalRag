"""聊天路由"""

from fastapi import APIRouter, Depends, HTTPException

from backend.models import ChatRequest
from backend.services.session_service import SessionStore

router = APIRouter(prefix="/api", tags=["chat"])


def get_rag_engine_dep():
    from backend.main import rag_engine
    return rag_engine


def get_store_dep():
    from backend.main import store
    return store


@router.post("/chat")
def chat(
    req: ChatRequest,
    rag_engine=Depends(get_rag_engine_dep),
    store: SessionStore = Depends(get_store_dep),
):
    session = store.get_session(req.session_id)
    if not session:
        raise HTTPException(404, "会话不存在")

    session.add_message("user", req.question)

    history = []
    for msg in session.messages[:-1]:
        history.append({"role": msg.role, "content": msg.content})

    try:
        result = rag_engine.query_with_history(question=req.question, history=history)

        session.add_message("assistant", result["answer"], result.get("sources", []))
        store.save()

        return {
            "answer": result["answer"],
            "sources": result.get("sources", []),
            "session": session.to_dict(),
        }
    except Exception as e:
        raise HTTPException(500, str(e))
