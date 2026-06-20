import sys, os
sys.path.insert(0, ".")
from database.db import SessionLocal
from database.models import Paper
from services.pdf_parser import extract_text_from_pdf

MAX_RAW_TEXT_LEN = 65000
db = SessionLocal()
papers = db.query(Paper).filter(Paper.status == "ready").all()
for p in papers:
    if not p.filepath or not os.path.exists(p.filepath):
        print(f"id={p.id} 文件不存在跳过")
        continue
    try:
        text = extract_text_from_pdf(p.filepath)
        db.query(Paper).filter(Paper.id == p.id).update({"raw_text": text[:MAX_RAW_TEXT_LEN]})
        db.commit()
        print(f"id={p.id} OK, 条数={text.count(chr(10))}, 前50={repr(text[:50])}")
    except Exception as e:
        print(f"id={p.id} 失败: {e}")
db.close()
print("完成")
