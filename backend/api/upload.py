import os
import uuid
import asyncio
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session
from database.db import get_db, SessionLocal
from database.models import Paper
from services.pdf_parser import extract_text_from_pdf, chunk_text
from services.rag_engine import index_chunks
from services.llm_client import extract_metadata
from dotenv import load_dotenv

load_dotenv()

router = APIRouter()
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "./uploads")
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
MAX_RAW_TEXT_LEN = 65000           # MySQL LONGTEXT 安全截断长度
os.makedirs(UPLOAD_DIR, exist_ok=True)


async def process_paper_background(paper_id: int, filepath: str):
    """后台协程：提取文本、向量化、抽取元数据"""
    db = SessionLocal()
    try:
        paper = db.query(Paper).filter(Paper.id == paper_id).first()
        if not paper:
            return

        # 提取文本
        raw_text = extract_text_from_pdf(filepath)
        collection_name = f"paper_{paper_id}"

        # 分块并向量化
        chunks = chunk_text(raw_text, chunk_size=500, overlap=50)
        if chunks:
            index_chunks(collection_name, chunks, paper_id)

        # LLM抽取元数据（60秒超时保护）
        try:
            metadata = await asyncio.wait_for(extract_metadata(raw_text), timeout=60)
        except asyncio.TimeoutError:
            metadata = {}

        # 更新数据库
        db.query(Paper).filter(Paper.id == paper_id).update({
            "raw_text": raw_text[:MAX_RAW_TEXT_LEN],
            "chroma_collection": collection_name,
            "title": metadata.get("title") or paper.filename,
            "authors": metadata.get("authors"),
            "pub_year": metadata.get("pub_year"),
            "journal": metadata.get("journal"),
            "keywords": metadata.get("keywords"),
            "research_method": metadata.get("research_method"),
            "conclusion": metadata.get("conclusion"),
            "status": "ready",
        })
        db.commit()

    except Exception as e:
        db.query(Paper).filter(Paper.id == paper_id).update({"status": "error"})
        db.commit()
    finally:
        db.close()


@router.post("/upload")
async def upload_paper(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="仅支持PDF格式文件")

    # 保存文件
    unique_name = f"{uuid.uuid4().hex}_{file.filename}"
    filepath = os.path.join(UPLOAD_DIR, unique_name)
    content = await file.read()

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="文件大小不能超过50MB")

    with open(filepath, "wb") as f:
        f.write(content)

    # 创建数据库记录
    paper = Paper(filename=file.filename, filepath=filepath, status="processing")
    db.add(paper)
    db.commit()
    db.refresh(paper)
    paper_id = paper.id
    filename = file.filename

    # 用 asyncio.create_task 在当前事件循环中异步执行，避免 asyncio.run 嵌套
    asyncio.create_task(process_paper_background(paper_id, filepath))

    return {
        "code": 200,
        "message": "上传成功，正在处理中",
        "data": {"paper_id": paper_id, "filename": filename, "status": "processing"},
    }


@router.post("/paper/{paper_id}/reparse")
async def reparse_paper(paper_id: int, db: Session = Depends(get_db)):
    """重新解析文献（更新分块策略后用于修复旧数据）"""
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="文献不存在")
    if not paper.filepath or not os.path.exists(paper.filepath):
        raise HTTPException(status_code=400, detail="原始文件不存在，无法重新解析")

    db.query(Paper).filter(Paper.id == paper_id).update({"status": "processing"})
    db.commit()

    from services.rag_engine import delete_collection
    delete_collection(f"paper_{paper_id}")

    asyncio.create_task(process_paper_background(paper_id, paper.filepath))
    return {"code": 200, "message": "已开始重新解析，请稍后刷新页面"}


@router.get("/paper/{paper_id}")
def get_paper_status(paper_id: int, db: Session = Depends(get_db)):
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="文献不存在")
    return {
        "code": 200,
        "data": {
            "id": paper.id,
            "filename": paper.filename,
            "title": paper.title,
            "authors": paper.authors,
            "pub_year": paper.pub_year,
            "journal": paper.journal,
            "keywords": paper.keywords,
            "research_method": paper.research_method,
            "conclusion": paper.conclusion,
            "status": paper.status,
            "upload_time": paper.upload_time.isoformat() if paper.upload_time else None,
        },
    }


@router.get("/papers")
def list_papers(db: Session = Depends(get_db)):
    papers = db.query(Paper).order_by(Paper.upload_time.desc()).all()
    return {
        "code": 200,
        "data": [
            {
                "id": p.id,
                "filename": p.filename,
                "title": p.title or p.filename,
                "authors": p.authors,
                "pub_year": p.pub_year,
                "status": p.status,
                "upload_time": p.upload_time.isoformat() if p.upload_time else None,
            }
            for p in papers
        ],
    }


@router.get("/paper/{paper_id}/rawtext")
def get_raw_text(paper_id: int, db: Session = Depends(get_db)):
    """获取文献原始提取文本（用于前端展示）"""
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="文献不存在")
    return {"code": 200, "data": {"raw_text": paper.raw_text or ""}}


@router.delete("/paper/{paper_id}")
def delete_paper(paper_id: int, db: Session = Depends(get_db)):
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="文献不存在")

    # 删除文件
    if os.path.exists(paper.filepath):
        os.remove(paper.filepath)

    # 删除向量集合
    if paper.chroma_collection:
        from services.rag_engine import delete_collection
        delete_collection(paper.chroma_collection)

    db.delete(paper)
    db.commit()
    return {"code": 200, "message": "删除成功"}
