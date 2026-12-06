from sqlalchemy import Column, Integer, String, Text, Float, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.core.database import Base

class Roadmap(Base):
    __tablename__ = "roadmaps"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    target_role = Column(String(255), nullable=False)
    timeframe_weeks = Column(Integer, default=12, nullable=False)
    current_readiness = Column(Float, default=0.0, nullable=False)
    target_readiness = Column(Float, default=100.0, nullable=False)
    overview = Column(Text, nullable=True)
    status = Column(String(50), default="active", nullable=False)  # active, completed, archived
    progress_percentage = Column(Float, default=0.0, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    user = relationship("User", back_populates="roadmaps")
    milestones = relationship("RoadmapMilestone", back_populates="roadmap", cascade="all, delete-orphan", order_by="RoadmapMilestone.order_index")


class RoadmapMilestone(Base):
    __tablename__ = "roadmap_milestones"

    id = Column(Integer, primary_key=True, index=True)
    roadmap_id = Column(Integer, ForeignKey("roadmaps.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    phase_label = Column(String(100), nullable=False)  # e.g., "Weeks 1-3: Core Foundations"
    order_index = Column(Integer, default=0, nullable=False)
    estimated_hours = Column(Integer, default=20, nullable=False)
    is_completed = Column(Boolean, default=False, nullable=False)
    completed_at = Column(DateTime, nullable=True)
    topics = Column(JSON, nullable=False, default=list)  # list of skill/topic names
    action_items = Column(JSON, nullable=False, default=list)  # list of objects: {id, title, is_done, resource_url}
    recommended_projects = Column(JSON, nullable=False, default=list)  # list of project titles or specs
    interview_focus = Column(JSON, nullable=False, default=list)  # list of key interview topics to prepare

    roadmap = relationship("Roadmap", back_populates="milestones")
