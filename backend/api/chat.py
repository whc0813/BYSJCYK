from __future__ import annotations
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from database.db import get_db, SessionLocal
from database.models import Paper, ChatSession, ChatMessage
from services.rag_engine import retrieve_relevant_chunks
from services.llm_client import chat_with_context_stream
import json

router = APIRouter()


class ChatRequest(BaseModel):
    paper_id: int
    session_id: int | None = None
    question: str


class NewSessionRequest(BaseModel):
    paper_id: int
    session_name: str = "新对话"


@router.post("/chat/session")
def create_session(req: NewSessionRequest, db: Session = Depends(get_db)):
    """创建新对话会话"""
    paper = db.query(Paper).filter(Paper.id == req.paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="文献不存在")

    session = ChatSession(paper_id=req.paper_id, session_name=req.session_name)
    db.add(session)
    db.commit()
    db.refresh(session)
    return {"code": 200, "data": {"session_id": session.id, "session_name": session.session_name}}


@router.get("/chat/sessions/{paper_id}")
def get_sessions(paper_id: int, db: Session = Depends(get_db)):
    """获取某文献下的所有会话"""
    sessions = db.query(ChatSession).filter(ChatSession.paper_id == paper_id).order_by(ChatSession.created_at.desc()).all()
    return {
        "code": 200,
        "data": [
            {"session_id": s.id, "session_name": s.session_name, "created_at": s.created_at.isoformat()}
            for s in sessions
        ],
    }


@router.get("/chat/history/{session_id}")
def get_history(session_id: int, db: Session = Depends(get_db)):
    """获取会话历史消息"""
    messages = db.query(ChatMessage).filter(ChatMessage.session_id == session_id).order_by(ChatMessage.created_at).all()
    return {
        "code": 200,
        "data": [{"role": m.role, "content": m.content, "created_at": m.created_at.isoformat()} for m in messages],
    }


@router.post("/chat")
async def chat(req: ChatRequest, db: Session = Depends(get_db)):
    """问答接口（流式响应）"""
    paper = db.query(Paper).filter(Paper.id == req.paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="文献不存在")
    if paper.status != "ready":
        raise HTTPException(status_code=400, detail="文献尚未处理完成")
    if not req.question.strip():
        raise HTTPException(status_code=400, detail="问题不能为空")

    # 获取或创建会话
    session_id = req.session_id
    if not session_id:
        session = ChatSession(paper_id=req.paper_id, session_name=req.question[:20])
        db.add(session)
        db.commit()
        db.refresh(session)
        session_id = session.id
    else:
        session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
        if not session:
            raise HTTPException(status_code=404, detail="会话不存在")

    # 获取历史消息
    history_msgs = db.query(ChatMessage).filter(ChatMessage.session_id == session_id).order_by(ChatMessage.created_at).all()
    history = [{"role": m.role, "content": m.content} for m in history_msgs]

    # RAG检索
    context_chunks = []
    if paper.chroma_collection:
        context_chunks = retrieve_relevant_chunks(paper.chroma_collection, req.question, top_k=8)

    # 保存用户消息
    user_msg = ChatMessage(session_id=session_id, role="user", content=req.question)
    db.add(user_msg)
    db.commit()

    async def stream_response():
        full_answer = ""
        try:
            # 先返回session_id，方便前端记录
            yield f"data: {json.dumps({'type': 'meta', 'session_id': session_id}, ensure_ascii=False)}\n\n"

            async for chunk in chat_with_context_stream(req.question, context_chunks, history):
                full_answer += chunk
                yield f"data: {json.dumps({'type': 'chunk', 'content': chunk}, ensure_ascii=False)}\n\n"

            # 保存AI回复到数据库
            save_db = SessionLocal()
            try:
                ai_msg = ChatMessage(session_id=session_id, role="assistant", content=full_answer)
                save_db.add(ai_msg)
                save_db.commit()
            finally:
                save_db.close()

            yield f"data: {json.dumps({'type': 'done'}, ensure_ascii=False)}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(stream_response(), media_type="text/event-stream")


@router.delete("/chat/session/{session_id}")
def delete_session(session_id: int, db: Session = Depends(get_db)):
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")
    db.delete(session)
    db.commit()
    return {"code": 200, "message": "删除成功"}
