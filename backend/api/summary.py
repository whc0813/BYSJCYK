from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from database.db import get_db, SessionLocal
from database.models import Paper, Summary
from services.llm_client import generate_summary, generate_summary_stream
import json

router = APIRouter()


@router.post("/summary/{paper_id}")
async def get_summary(paper_id: int, force: bool = False, db: Session = Depends(get_db)):
    """生成文献摘要（流式SSE响应）"""
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="文献不存在")
    if paper.status != "ready":
        raise HTTPException(status_code=400, detail="文献尚未处理完成，请稍后再试")
    if not paper.raw_text:
        raise HTTPException(status_code=400, detail="文献文本内容为空")

    # force=True 时删除旧摘要
    if force:
        db.query(Summary).filter(Summary.paper_id == paper_id).delete()
        db.commit()

    # 如果已有摘要，直接返回缓存
    existing = db.query(Summary).filter(Summary.paper_id == paper_id).first()
    if existing:
        async def cached_stream():
            yield f"data: {json.dumps({'type': 'chunk', 'content': existing.summary_text}, ensure_ascii=False)}\n\n"
            yield f"data: {json.dumps({'type': 'done'}, ensure_ascii=False)}\n\n"
        return StreamingResponse(cached_stream(), media_type="text/event-stream")

    async def stream_and_save():
        full_text = ""
        try:
            async for chunk in generate_summary_stream(paper.raw_text):
                full_text += chunk
                yield f"data: {json.dumps({'type': 'chunk', 'content': chunk}, ensure_ascii=False)}\n\n"

            # 保存摘要到数据库
            save_db = SessionLocal()
            try:
                new_summary = Summary(paper_id=paper_id, summary_text=full_text)
                save_db.add(new_summary)
                save_db.commit()
            finally:
                save_db.close()

            yield f"data: {json.dumps({'type': 'done'}, ensure_ascii=False)}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(stream_and_save(), media_type="text/event-stream")


@router.get("/summary/{paper_id}")
def get_existing_summary(paper_id: int, db: Session = Depends(get_db)):
    """获取已存在的摘要"""
    summary = db.query(Summary).filter(Summary.paper_id == paper_id).first()
    if not summary:
        raise HTTPException(status_code=404, detail="摘要不存在，请先生成摘要")
    return {"code": 200, "data": {"summary": summary.summary_text, "created_at": summary.created_at.isoformat()}}
