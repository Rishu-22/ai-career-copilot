"""
Pydantic schemas for Phase 12: Structured Knowledge System.

Knowledge categories:
  - interview_guide: Interview cheat sheets, domain rubrics, behavioural techniques
  - architecture_pattern: System design playbooks, cloud blueprints, scalability patterns
  - skill_benchmark: Competency checklists, level indicators (Junior -> Staff)
  - career_roadmap: Progression guides, role transitions
  - tech_playbook: Language/framework best practices, production readiness checklists
"""

from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


KNOWLEDGE_CATEGORIES = [
    "interview_guide",
    "architecture_pattern",
    "skill_benchmark",
    "career_roadmap",
    "tech_playbook",
]


class KnowledgeItemBase(BaseModel):
    category: str = Field(..., description="Knowledge domain category")
    title: str = Field(..., min_length=3, max_length=255, description="Article or guide title")
    content: Dict[str, Any] = Field(..., description="Structured JSON payload (sections, summary, key points, code snippets)")
    tags: List[str] = Field(default_factory=list, description="Searchable tags or skill keywords")


class KnowledgeItemCreate(KnowledgeItemBase):
    is_system: Optional[bool] = Field(default=False, description="System-level default or custom user note")


class KnowledgeItemUpdate(BaseModel):
    category: Optional[str] = Field(default=None)
    title: Optional[str] = Field(default=None, min_length=3, max_length=255)
    content: Optional[Dict[str, Any]] = Field(default=None)
    tags: Optional[List[str]] = Field(default=None)


class KnowledgeItemOut(KnowledgeItemBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    is_system: bool
    created_at: datetime
    updated_at: datetime


class KnowledgeSearchQuery(BaseModel):
    query: Optional[str] = None
    category: Optional[str] = None
    tag: Optional[str] = None
