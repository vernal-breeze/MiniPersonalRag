"""会话管理路由"""

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pathlib import Path

from backend.models import CreateSessionRequest, RenameRequest
from backend.services.session_service import SessionStore

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


def get_store_dep():
    from backend.main import store
    return store


@router.get("")
def get_sessions(store: SessionStore = Depends(get_store_dep)):
    return [s.to_dict() for s in store.get_all_sessions()]


@router.post("")
def create_session(req: CreateSessionRequest, store: SessionStore = Depends(get_store_dep)):
    session = store.create_session(title=req.title)
    return session.to_dict()


@router.get("/{session_id}")
def get_session(session_id: str, store: SessionStore = Depends(get_store_dep)):
    session = store.get_session(session_id)
    if not session:
        raise HTTPException(404, "会话不存在")
    return session.to_dict()


@router.delete("/{session_id}")
def delete_session(session_id: str, store: SessionStore = Depends(get_store_dep)):
    if not store.delete_session(session_id):
        raise HTTPException(404, "会话不存在")
    return {"success": True}


@router.put("/{session_id}/rename")
def rename_session(session_id: str, req: RenameRequest, store: SessionStore = Depends(get_store_dep)):
    if not store.rename_session(session_id, req.title.strip()):
        raise HTTPException(404, "会话不存在")
    return {"success": True}


@router.get("/{session_id}/export")
def export_session(session_id: str, store: SessionStore = Depends(get_store_dep)):
    session = store.get_session(session_id)
    if not session:
        raise HTTPException(404, "会话不存在")

    export_dir = Path(__file__).parent.parent.parent / "exports"
    export_dir.mkdir(exist_ok=True)
    filename = f"{session.title}_{session.id}.md"
    filename = "".join(c for c in filename if c not in r'\/:*?"<>|')
    filepath = export_dir / filename

    store.export_session(session_id, str(filepath))
    return FileResponse(str(filepath), filename=filename, media_type="text/markdown")
