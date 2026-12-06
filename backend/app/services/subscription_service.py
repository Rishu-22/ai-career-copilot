"""
Subscription & Usage Domain Service for Phase 13.

Provides default tier catalog seeding (Free, Pro, Premium),
usage accounting, quota verification, and simulated checkout/webhook handling.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session

from app.models.subscription import Plan, Subscription, Payment, Usage
from app.models.user import User

DEFAULT_PLANS: List[Dict[str, Any]] = [
    {
        "name": "Free Tier",
        "slug": "free",
        "price": 0.0,
        "currency": "USD",
        "interval": "monthly",
        "usage_limits": {
            "jobs_per_month": 5,
            "resumes_per_month": 3,
            "projects_per_month": 1,
            "interviews_per_month": 2,
        },
        "features": [
            "5 Job Analyses per month",
            "3 ATS Resume exports",
            "1 AI Project Generation",
            "2 Mock Interview sessions",
            "Standard ATS keyword matching"
        ]
    },
    {
        "name": "Pro",
        "slug": "pro",
        "price": 29.0,
        "currency": "USD",
        "interval": "monthly",
        "usage_limits": {
            "jobs_per_month": 50,
            "resumes_per_month": 30,
            "projects_per_month": 15,
            "interviews_per_month": 25,
        },
        "features": [
            "50 Job Analyses per month",
            "30 ATS Resumes with AI bullet enhancer",
            "15 Full Stack & Embedded IoT Projects",
            "25 Mock Interview sessions with Rubric Scoring",
            "Direct GitHub 1-click publishing",
            "Personalized Career Roadmaps"
        ]
    },
    {
        "name": "Premium Enterprise",
        "slug": "premium",
        "price": 79.0,
        "currency": "USD",
        "interval": "monthly",
        "usage_limits": {
            "jobs_per_month": 999,
            "resumes_per_month": 999,
            "projects_per_month": 999,
            "interviews_per_month": 999,
        },
        "features": [
            "Unlimited Job Analyses",
            "Unlimited ATS Resumes & DOCX/PDF Exports",
            "Unlimited AI Project Scaffolds & Hardware IoT diagrams",
            "Unlimited Mock Interview simulations",
            "Priority AI provider routing",
            "Custom Knowledge Base creation",
            "Dedicated mentorship channels"
        ]
    }
]


def seed_default_plans(db: Session) -> int:
    """Idempotently seed standard SaaS subscription tiers."""
    added = 0
    for p_data in DEFAULT_PLANS:
        existing = db.query(Plan).filter(Plan.slug == p_data["slug"]).first()
        if not existing:
            plan = Plan(
                name=p_data["name"],
                slug=p_data["slug"],
                price=p_data["price"],
                currency=p_data["currency"],
                interval=p_data["interval"],
                usage_limits=p_data["usage_limits"],
                features=p_data["features"],
                is_active=True,
                created_at=datetime.now(timezone.utc),
            )
            db.add(plan)
            added += 1
    if added > 0:
        db.commit()
    return added


def get_or_create_user_subscription(db: Session, user: User) -> Subscription:
    """Ensure user has an active subscription record (defaulting to Free)."""
    sub = db.query(Subscription).filter(Subscription.user_id == user.id).first()
    if not sub:
        seed_default_plans(db)
        free_plan = db.query(Plan).filter(Plan.slug == "free").first()
        sub = Subscription(
            user_id=user.id,
            plan_id=free_plan.id,
            status="active",
            provider="system",
            current_period_start=datetime.now(timezone.utc),
            current_period_end=datetime.now(timezone.utc) + timedelta(days=3650),
            cancel_at_period_end=False,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        db.add(sub)
        db.commit()
        db.refresh(sub)
    return sub


def get_current_month_usage(db: Session, user_id: int) -> Usage:
    """Fetch or initialize the current calendar month usage record."""
    current_month = datetime.now(timezone.utc).strftime("%Y-%m")
    usage = db.query(Usage).filter(Usage.user_id == user_id, Usage.month_year == current_month).first()
    if not usage:
        usage = Usage(
            user_id=user_id,
            month_year=current_month,
            job_analyses_count=0,
            resume_generations_count=0,
            project_generations_count=0,
            interview_sessions_count=0,
            updated_at=datetime.now(timezone.utc),
        )
        db.add(usage)
        db.commit()
        db.refresh(usage)
    return usage


def check_and_increment_usage(db: Session, user: User, metric: str) -> bool:
    """
    Verifies that the user has remaining quota under their current plan for the specified metric.
    Metrics: 'job_analyses_count', 'resume_generations_count', 'project_generations_count', 'interview_sessions_count'
    Returns True if permitted and incremented, False if limit exceeded.
    """
    sub = get_or_create_user_subscription(db, user)
    plan = db.query(Plan).filter(Plan.id == sub.plan_id).first()
    limits = plan.usage_limits if plan else {}

    metric_limit_map = {
        "job_analyses_count": limits.get("jobs_per_month", 5),
        "resume_generations_count": limits.get("resumes_per_month", 3),
        "project_generations_count": limits.get("projects_per_month", 1),
        "interview_sessions_count": limits.get("interviews_per_month", 2),
    }

    limit = metric_limit_map.get(metric, 9999)
    usage = get_current_month_usage(db, user.id)
    current_val = getattr(usage, metric, 0)

    if current_val >= limit:
        return False

    setattr(usage, metric, current_val + 1)
    usage.updated_at = datetime.now(timezone.utc)
    db.commit()
    return True
