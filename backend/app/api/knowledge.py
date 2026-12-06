"""
FastAPI router for Phase 12: Structured Knowledge System.

Endpoints:
  POST   /knowledge/seed        - Seeds built-in system guides (idempotent)
  GET    /knowledge             - List & search knowledge items (filter by category, tag, search query)
  GET    /knowledge/categories  - List available categories with counts
  GET    /knowledge/{id}        - Retrieve single knowledge item
  POST   /knowledge             - Create a custom knowledge item
  PUT    /knowledge/{id}        - Update knowledge item
  DELETE /knowledge/{id}        - Delete custom knowledge item
"""

from typing import List, Optional
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.core.database import get_db
from app.core.cache import response_cache
from app.api.deps import get_current_active_user
from app.models import KnowledgeItem
from app.models.user import User
from app.schemas.knowledge import (
    KnowledgeItemCreate,
    KnowledgeItemOut,
    KnowledgeItemUpdate,
    KNOWLEDGE_CATEGORIES,
)
from app.services.knowledge_service import SEED_KNOWLEDGE_ITEMS

router = APIRouter(prefix="/knowledge", tags=["Knowledge Base"])


@router.post("/seed", status_code=status.HTTP_200_OK)
def seed_system_knowledge(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Seed initial system-level knowledge guides if they do not exist."""
    created_count = 0
    for item in SEED_KNOWLEDGE_ITEMS:
        exists = db.query(KnowledgeItem).filter(KnowledgeItem.title == item["title"]).first()
        if not exists:
            k = KnowledgeItem(
                category=item["category"],
                title=item["title"],
                content=item["content"],
                tags=item["tags"],
                is_system=True,
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc),
            )
            db.add(k)
            created_count += 1
    if created_count > 0:
        db.commit()
        response_cache.invalidate("knowledge:categories")
    return {"message": f"Knowledge base seeded. Added {created_count} items."}


@router.get("/categories")
def get_categories(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Return available categories with count of available items (cached)."""
    cache_key = "knowledge:categories"
    cached = response_cache.get(cache_key)
    if cached is not None:
        return cached

    results = []
    for cat in KNOWLEDGE_CATEGORIES:
        count = db.query(KnowledgeItem).filter(KnowledgeItem.category == cat).count()
        results.append({"category": cat, "count": count})
    response_cache.set(cache_key, results, ttl_seconds=180)
    return results


@router.get("", response_model=List[KnowledgeItemOut])
def list_knowledge(
    category: Optional[str] = Query(default=None),
    tag: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """List knowledge items with optional search query, category, or tag filtering."""
    query = db.query(KnowledgeItem)

    if category:
        query = query.filter(KnowledgeItem.category == category)

    if q:
        search_filter = f"%{q.strip().lower()}%"
        query = query.filter(
            or_(
                KnowledgeItem.title.ilike(search_filter),
                KnowledgeItem.category.ilike(search_filter),
            )
        )

    items = query.order_by(KnowledgeItem.is_system.desc(), KnowledgeItem.created_at.desc()).offset(skip).limit(limit).all()

    # In-memory filter for tags if specified (JSON column list handling)
    if tag:
        tag_lower = tag.strip().lower()
        items = [it for it in items if any(tag_lower in str(t).lower() for t in (it.tags or []))]

    return items


@router.get("/{item_id}", response_model=KnowledgeItemOut)
def get_knowledge_item(
    item_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Retrieve full details for a single knowledge item."""
    item = db.query(KnowledgeItem).filter(KnowledgeItem.id == item_id).first()
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Knowledge item {item_id} not found"
        )
    return item


@router.post("", response_model=KnowledgeItemOut, status_code=status.HTTP_201_CREATED)
def create_knowledge_item(
    payload: KnowledgeItemCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Create a new custom knowledge guide."""
    if payload.category not in KNOWLEDGE_CATEGORIES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid category '{payload.category}'. Must be one of: {KNOWLEDGE_CATEGORIES}"
        )

    k = KnowledgeItem(
        category=payload.category,
        title=payload.title.strip(),
        content=payload.content,
        tags=payload.tags,
        is_system=payload.is_system or False,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    db.add(k)
    db.commit()
    db.refresh(k)
    response_cache.invalidate("knowledge:categories")
    return k


@router.put("/{item_id}", response_model=KnowledgeItemOut)
def update_knowledge_item(
    item_id: int,
    payload: KnowledgeItemUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Update a custom knowledge guide."""
    item = db.query(KnowledgeItem).filter(KnowledgeItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Knowledge item {item_id} not found")

    if payload.category is not None:
        if payload.category not in KNOWLEDGE_CATEGORIES:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid category")
        item.category = payload.category

    if payload.title is not None:
        item.title = payload.title.strip()

    if payload.content is not None:
        item.content = payload.content

    if payload.tags is not None:
        item.tags = payload.tags

    item.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(item)
    response_cache.invalidate("knowledge:categories")
    return item


@router.delete("/{item_id}")
def delete_knowledge_item(
    item_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Delete a knowledge item."""
    item = db.query(KnowledgeItem).filter(KnowledgeItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Knowledge item {item_id} not found")

    db.delete(item)
    db.commit()
    response_cache.invalidate("knowledge:categories")
    return {"message": f"Knowledge item {item_id} deleted successfully"}
