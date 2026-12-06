"""
Database performance index provisioning and live connectivity diagnostics.
"""

import time
from typing import Any, Dict, List
from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session


RECOMMENDED_INDEXES: List[tuple[str, str, str]] = [
    ("ix_applications_user_status", "applications", "user_id, status"),
    ("ix_notifications_user_read", "notifications", "user_id, is_read"),
    ("ix_ai_requests_user_created", "ai_requests", "user_id, created_at"),
    ("ix_knowledge_items_category", "knowledge_items", "category"),
    ("ix_resumes_user_created", "resumes", "user_id, created_at"),
    ("ix_projects_user_created", "projects", "user_id, created_at"),
]


def ensure_performance_indexes(engine: Engine) -> List[str]:
    """
    Create composite/query-path indexes idempotently using CREATE INDEX IF NOT EXISTS.
    Works across SQLite and PostgreSQL.
    """
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())
    created: List[str] = []

    with engine.begin() as conn:
        for index_name, table_name, columns in RECOMMENDED_INDEXES:
            if table_name not in existing_tables:
                continue
            conn.execute(
                text(f"CREATE INDEX IF NOT EXISTS {index_name} ON {table_name} ({columns})")
            )
            created.append(index_name)

    return created


def get_db_diagnostics(db: Session) -> Dict[str, Any]:
    """Run a lightweight SELECT 1 health probe and report latency + table count."""
    start = time.perf_counter()
    try:
        db.execute(text("SELECT 1"))
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        bind = db.get_bind()
        tables = inspect(bind).get_table_names() if bind is not None else []
        return {
            "status": "connected",
            "dialect": bind.dialect.name if bind is not None else "unknown",
            "latency_ms": latency_ms,
            "table_count": len(tables),
        }
    except Exception as exc:
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        return {
            "status": "error",
            "latency_ms": latency_ms,
            "error": str(exc),
        }
