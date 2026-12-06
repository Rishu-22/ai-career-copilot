from sqlalchemy import Column, Integer, String, Text, Float, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.core.database import Base

class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    company = Column(String(255), nullable=False)
    location = Column(String(255), nullable=True)
    employment_type = Column(String(100), nullable=True)  # Full-time, Remote, Contract, etc.
    raw_description = Column(Text, nullable=False)
    url = Column(String(500), nullable=True)
    salary_info = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    user = relationship("User", back_populates="jobs")
    analysis = relationship("JobAnalysis", back_populates="job", uselist=False, cascade="all, delete-orphan")
    applications = relationship("Application", back_populates="job")


class JobAnalysis(Base):
    __tablename__ = "job_analyses"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # AI Extracted elements
    seniority = Column(String(100), nullable=True)
    required_skills = Column(JSON, nullable=False, default=list)
    preferred_skills = Column(JSON, nullable=False, default=list)
    languages = Column(JSON, nullable=False, default=list)
    frameworks = Column(JSON, nullable=False, default=list)
    databases = Column(JSON, nullable=False, default=list)
    cloud_devops = Column(JSON, nullable=False, default=list)
    responsibilities = Column(JSON, nullable=False, default=list)
    experience_requirements = Column(String(255), nullable=True)
    education_requirements = Column(String(255), nullable=True)
    certifications = Column(JSON, nullable=False, default=list)
    soft_skills = Column(JSON, nullable=False, default=list)
    keywords = Column(JSON, nullable=False, default=list)
    interview_topics = Column(JSON, nullable=False, default=list)

    # Match Engine Scores
    overall_match = Column(Float, default=0.0, nullable=False)
    technical_match = Column(Float, default=0.0, nullable=False)
    experience_match = Column(Float, default=0.0, nullable=False)
    project_match = Column(Float, default=0.0, nullable=False)
    education_match = Column(Float, default=0.0, nullable=False)
    keyword_match = Column(Float, default=0.0, nullable=False)
    
    match_explanations = Column(JSON, nullable=False, default=dict)
    skill_gaps = Column(JSON, nullable=False, default=list)
    recommended_project_ideas = Column(JSON, nullable=False, default=list)
    
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    job = relationship("Job", back_populates="analysis")
    user = relationship("User", back_populates="job_analyses")
