from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database.db import get_db, SessionLocal
from database.models import Paper, Recommendation
from services.cnki_crawler import search_cnki
from services.llm_client import generate_recommendation_reason, extract_metadata
import asyncio

router = APIRouter()


@router.post("/recommendations/{paper_id}")
async def generate_recommendations(paper_id: int, db: Session = Depends(get_db)):
    """生成文献推荐（爬取知网 + 千问3生成推荐理由）"""
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="文献不存在")
    if paper.status != "ready":
        raise HTTPException(status_code=400, detail="文献尚未处理完成")

    # 如果已有推荐记录，直接返回
    existing = db.query(Recommendation).filter(Recommendation.paper_id == paper_id).all()
    if existing:
        return {
            "code": 200,
            "data": [
                {
                    "id": r.id,
                    "rec_title": r.rec_title,
                    "rec_authors": r.rec_authors,
                    "rec_year": r.rec_year,
                    "rec_source": r.rec_source,
                    "rec_url": r.rec_url,
                    "reason": r.reason,
                }
                for r in existing
            ],
        }

    # 提前读取需要的字段，避免后续 session 失效
    paper_keywords = paper.keywords or ""
    paper_conclusion = paper.conclusion or ""
    paper_raw_text = paper.raw_text or ""
    paper_title = paper.title or ""
    paper_authors = paper.authors or ""
    paper_pub_year = paper.pub_year or ""
    paper_journal = paper.journal or ""
    paper_research_method = paper.research_method or ""

    # keywords/conclusion 为空时，先自动补充元数据
    if not paper_keywords and not paper_conclusion:
        if not paper_raw_text:
            raise HTTPException(status_code=400, detail="文献尚未解析，请先重新解析后再生成推荐")
        try:
            metadata = await asyncio.wait_for(extract_metadata(paper_raw_text), timeout=60)
            paper_keywords = metadata.get("keywords") or ""
            paper_conclusion = metadata.get("conclusion") or ""
            fix_db = SessionLocal()
            try:
                fix_db.query(Paper).filter(Paper.id == paper_id).update({
                    "keywords": paper_keywords,
                    "conclusion": paper_conclusion,
                    "authors": metadata.get("authors") or paper_authors,
                    "pub_year": metadata.get("pub_year") or paper_pub_year,
                    "journal": metadata.get("journal") or paper_journal,
                    "research_method": metadata.get("research_method") or paper_research_method,
                })
                fix_db.commit()
            finally:
                fix_db.close()
        except Exception:
            pass

    # 提取关键词
    keywords = []
    if paper_keywords:
        keywords = [kw.strip() for kw in paper_keywords.split(",") if kw.strip()]
    # 关键词为空时，从结论中截取短句作为搜索词
    if not keywords and paper_conclusion:
        import re as _re
        sentences = _re.split(r'[，。；、\s]+', paper_conclusion)
        keywords = [s.strip() for s in sentences if 4 <= len(s.strip()) <= 20][:3]
    # 仍然为空，报错提示
    if not keywords:
        raise HTTPException(status_code=400, detail="无法提取关键词，请先生成摘要或重新解析文献后再试")

    # 多组关键词分批搜索：每组取3个关键词组合，最多搜3批
    keyword_groups = []
    for i in range(0, min(len(keywords), 9), 3):
        group = keywords[i:i+3]
        if group:
            keyword_groups.append(group)
    if not keyword_groups:
        keyword_groups = [keywords[:3]]

    # 并行搜索各组关键词
    search_tasks = [search_cnki(group, max_results=5) for group in keyword_groups]
    search_results = await asyncio.gather(*search_tasks, return_exceptions=True)

    # 合并并按标题去重，最多取10条
    seen_titles = set()
    cnki_results = []
    for batch in search_results:
        if isinstance(batch, Exception):
            continue
        for item in batch:
            t = item.get("rec_title", "").strip()
            if t and t not in seen_titles:
                seen_titles.add(t)
                cnki_results.append(item)
                if len(cnki_results) >= 10:
                    break
        if len(cnki_results) >= 10:
            break

    paper_info = {
        "title": paper_title,
        "keywords": paper_keywords,
        "conclusion": paper_conclusion,
    }

    # 并行生成所有推荐理由
    reason_tasks = [
        generate_recommendation_reason(
            paper_info=paper_info,
            rec_title=item["rec_title"],
            rec_abstract=item.get("rec_abstract", ""),
        )
        for item in cnki_results
    ]
    reasons = await asyncio.gather(*reason_tasks, return_exceptions=True)

    saved_recs = []
    for item, reason in zip(cnki_results, reasons):
        if isinstance(reason, Exception):
            reason = "该文献与主题相关，可供参考。"
        rec = Recommendation(
            paper_id=paper_id,
            rec_title=item["rec_title"],
            rec_authors=item.get("rec_authors", ""),
            rec_year=item.get("rec_year", ""),
            rec_source=item.get("rec_source", ""),
            rec_url=item.get("rec_url", ""),
            reason=reason,
        )
        db.add(rec)
        db.commit()
        db.refresh(rec)
        saved_recs.append(rec)

    return {
        "code": 200,
        "data": [
            {
                "id": r.id,
                "rec_title": r.rec_title,
                "rec_authors": r.rec_authors,
                "rec_year": r.rec_year,
                "rec_source": r.rec_source,
                "rec_url": r.rec_url,
                "reason": r.reason,
            }
            for r in saved_recs
        ],
    }


@router.get("/recommendations/{paper_id}")
def get_recommendations(paper_id: int, db: Session = Depends(get_db)):
    """获取已有推荐记录"""
    recs = db.query(Recommendation).filter(Recommendation.paper_id == paper_id).all()
    return {
        "code": 200,
        "data": [
            {
                "id": r.id,
                "rec_title": r.rec_title,
                "rec_authors": r.rec_authors,
                "rec_year": r.rec_year,
                "rec_source": r.rec_source,
                "rec_url": r.rec_url,
                "reason": r.reason,
            }
            for r in recs
        ],
    }


@router.delete("/recommendations/{paper_id}")
def clear_recommendations(paper_id: int, db: Session = Depends(get_db)):
    """清除推荐记录（允许重新生成）"""
    db.query(Recommendation).filter(Recommendation.paper_id == paper_id).delete()
    db.commit()
    return {"code": 200, "message": "推荐记录已清除"}
