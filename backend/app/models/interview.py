from sqlalchemy import Column, Integer, String, Text, Float, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.core.database import Base

class Interview(Base):
    __tablename__ = "interviews"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id", ondelete="SET NULL"), nullable=True, index=True)
    role_title = Column(String(255), nullable=False)
    interview_type = Column(String(50), default="Technical", nullable=False)  # Technical, Behavioral, HR, System Design, Project
    difficulty = Column(String(50), default="Medium", nullable=False)  # Easy, Medium, Hard
    status = Column(String(50), default="in_progress", nullable=False)  # in_progress, completed, abandoned
    score = Column(Float, default=0.0, nullable=False)
    feedback_summary = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    completed_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="interviews")
    questions = relationship("InterviewQuestion", back_populates="interview", cascade="all, delete-orphan")
    result = relationship("InterviewResult", back_populates="interview", uselist=False, cascade="all, delete-orphan")


class InterviewQuestion(Base):
    __tablename__ = "interview_questions"

    id = Column(Integer, primary_key=True, index=True)
    interview_id = Column(Integer, ForeignKey("interviews.id", ondelete="CASCADE"), nullable=False, index=True)
    question_text = Column(Text, nullable=False)
    category = Column(String(50), nullable=False)  # Technical, HR, Behavioral, System Design, Coding, Project
    difficulty = Column(String(50), default="Medium", nullable=False)
    suggested_answer = Column(Text, nullable=True)
    user_answer = Column(Text, nullable=True)
    ai_evaluation = Column(Text, nullable=True)
    score = Column(Float, default=0.0, nullable=False)
    time_spent_seconds = Column(Integer, default=0, nullable=False)

    interview = relationship("Interview", back_populates="questions")


class InterviewResult(Base):
    __tablename__ = "interview_results"

    id = Column(Integer, primary_key=True, index=True)
    interview_id = Column(Integer, ForeignKey("interviews.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    overall_score = Column(Float, default=0.0, nullable=False)
    technical_depth_score = Column(Float, default=0.0, nullable=False)
    communication_score = Column(Float, default=0.0, nullable=False)
    problem_solving_score = Column(Float, default=0.0, nullable=False)
    project_knowledge_score = Column(Float, default=0.0, nullable=False)
    strengths = Column(JSON, nullable=False, default=list)
    weaknesses = Column(JSON, nullable=False, default=list)
    recommendations = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    interview = relationship("Interview", back_populates="result")
