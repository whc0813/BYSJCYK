from sqlalchemy import Column, Integer, String, Text, DateTime, Enum, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database.db import Base


class Paper(Base):
    __tablename__ = "papers"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    filepath = Column(String(512), nullable=False)
    title = Column(String(512))
    authors = Column(String(512))
    pub_year = Column(String(20))
    journal = Column(String(255))
    keywords = Column(String(512))
    research_method = Column(Text)
    conclusion = Column(Text)
    raw_text = Column(Text)
    chroma_collection = Column(String(128))
    upload_time = Column(DateTime, default=func.now())
    status = Column(Enum("processing", "ready", "error"), default="processing")

    summaries = relationship("Summary", back_populates="paper", cascade="all, delete")
    sessions = relationship("ChatSession", back_populates="paper", cascade="all, delete")
    recommendations = relationship("Recommendation", back_populates="paper", cascade="all, delete")


class Summary(Base):
    __tablename__ = "summaries"

    id = Column(Integer, primary_key=True, index=True)
    paper_id = Column(Integer, ForeignKey("papers.id"), nullable=False)
    summary_text = Column(Text, nullable=False)
    created_at = Column(DateTime, default=func.now())

    paper = relationship("Paper", back_populates="summaries")


class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id = Column(Integer, primary_key=True, index=True)
    paper_id = Column(Integer, ForeignKey("papers.id"), nullable=False)
    session_name = Column(String(255), default="新对话")
    created_at = Column(DateTime, default=func.now())

    paper = relationship("Paper", back_populates="sessions")
    messages = relationship("ChatMessage", back_populates="session", cascade="all, delete")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("chat_sessions.id"), nullable=False)
    role = Column(Enum("user", "assistant"), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=func.now())

    session = relationship("ChatSession", back_populates="messages")


class Recommendation(Base):
    __tablename__ = "recommendations"

    id = Column(Integer, primary_key=True, index=True)
    paper_id = Column(Integer, ForeignKey("papers.id"), nullable=False)
    rec_title = Column(String(512), nullable=False)
    rec_authors = Column(String(512))
    rec_year = Column(String(20))
    rec_source = Column(String(255))
    rec_url = Column(String(1024))
    reason = Column(Text)
    created_at = Column(DateTime, default=func.now())

    paper = relationship("Paper", back_populates="recommendations")
