from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.core.database import Base

class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    slug = Column(String(255), nullable=False, index=True)
    tagline = Column(String(500), nullable=True)
    description = Column(Text, nullable=False)
    category = Column(String(100), nullable=False)  # Web, Mobile, AI/ML, Embedded, IoT, Cloud, DevOps, etc.
    difficulty = Column(String(50), default="Intermediate", nullable=False)  # Beginner, Intermediate, Advanced
    estimated_hours = Column(Integer, default=20, nullable=False)
    
    # Metadata & Tech
    tech_stack = Column(JSON, nullable=False, default=list)
    architecture_overview = Column(Text, nullable=True)
    features = Column(JSON, nullable=False, default=list)
    
    # Embedded / IoT fields
    is_iot = Column(Boolean, default=False, nullable=False)
    hardware_components = Column(JSON, nullable=True, default=list)
    pin_configuration = Column(JSON, nullable=True, default=list)
    wiring_table = Column(JSON, nullable=True, default=list)
    circuit_diagram_ascii = Column(Text, nullable=True)
    simulation_notes = Column(Text, nullable=True)

    # Resume & Interview value
    resume_bullets = Column(JSON, nullable=False, default=list)
    interview_talking_points = Column(JSON, nullable=False, default=list)
    interview_qa = Column(JSON, nullable=False, default=list)
    
    # Validation status
    validation_status = Column(String(50), default="VALIDATED", nullable=False)  # VALIDATED, WARNING, FAILED
    validation_report = Column(JSON, nullable=True, default=dict)
    
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    user = relationship("User", back_populates="projects")
    versions = relationship("ProjectVersion", back_populates="project", cascade="all, delete-orphan")
    files = relationship("ProjectFile", back_populates="project", cascade="all, delete-orphan")
    github_repositories = relationship("GitHubRepository", back_populates="project")


class ProjectVersion(Base):
    __tablename__ = "project_versions"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    version_number = Column(Integer, nullable=False)
    changelog = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    project = relationship("Project", back_populates="versions")


class ProjectFile(Base):
    __tablename__ = "project_files"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    file_path = Column(String(500), nullable=False)  # e.g. "src/main.py", "frontend/package.json"
    content = Column(Text, nullable=False)
    language = Column(String(50), nullable=False)  # python, typescript, json, markdown, cpp, c, etc.
    is_entrypoint = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    project = relationship("Project", back_populates="files")
