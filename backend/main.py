from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import os

load_dotenv()

from database.db import engine, Base
from database import models  # noqa: F401 — 触发模型注册
from api import upload, summary, chat, recommendations

# 自动创建数据库表
Base.metadata.create_all(bind=engine)

app = FastAPI(title="智能学术助手 API", version="1.0.0")

# 跨域配置
origins = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(upload.router, prefix="/api", tags=["文献管理"])
app.include_router(summary.router, prefix="/api", tags=["摘要生成"])
app.include_router(chat.router, prefix="/api", tags=["智能问答"])
app.include_router(recommendations.router, prefix="/api", tags=["文献推荐"])


@app.get("/")
def root():
    return {"message": "智能学术助手后端服务运行中", "docs": "/docs"}
