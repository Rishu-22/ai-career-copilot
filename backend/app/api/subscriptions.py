"""
FastAPI router for Phase 13: Subscriptions, Billing & Usage Limits.

Endpoints:
  GET    /subscriptions/plans             - List all available subscription tiers
  GET    /subscriptions/current           - Current user subscription details & plan
  GET    /subscriptions/usage             - Current month usage metrics vs plan quotas
  POST   /subscriptions/checkout-session  - Initiate Stripe/mock checkout flow
  POST   /subscriptions/upgrade           - Immediate plan switch (test/demo mode)
  POST   /subscriptions/cancel            - Mark subscription to cancel at period end
"""

from typing import List
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.cache import response_cache
from app.api.deps import get_current_active_user
from app.models.subscription import Plan, Subscription, Payment, Usage
from app.models.user import User
from app.schemas.subscription import (
    PlanOut,
    SubscriptionOut,
    UsageOut,
    CheckoutSessionRequest,
    CheckoutSessionResponse,
    UpgradePlanRequest,
)
from app.services.subscription_service import (
    seed_default_plans,
    get_or_create_user_subscription,
    get_current_month_usage,
)

router = APIRouter(prefix="/subscriptions", tags=["Subscriptions & Billing"])


@router.get("/plans", response_model=List[PlanOut])
def list_plans(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Retrieve all available subscription plans (cached)."""
    cache_key = "subscriptions:plans"
    cached = response_cache.get(cache_key)
    if cached is not None:
        return cached

    seed_default_plans(db)
    plans = db.query(Plan).filter(Plan.is_active == True).order_by(Plan.price.asc()).all()
    serialized = [PlanOut.model_validate(p).model_dump() for p in plans]
    response_cache.set(cache_key, serialized, ttl_seconds=300)
    return serialized


@router.get("/current", response_model=SubscriptionOut)
def get_current_subscription(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get the authenticated user's current subscription tier."""
    return get_or_create_user_subscription(db, current_user)


@router.get("/usage", response_model=UsageOut)
def get_user_usage(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get the current month's feature consumption versus plan quotas."""
    sub = get_or_create_user_subscription(db, current_user)
    plan = db.query(Plan).filter(Plan.id == sub.plan_id).first()
    usage = get_current_month_usage(db, current_user.id)

    return UsageOut(
        month_year=usage.month_year,
        job_analyses_count=usage.job_analyses_count,
        resume_generations_count=usage.resume_generations_count,
        project_generations_count=usage.project_generations_count,
        interview_sessions_count=usage.interview_sessions_count,
        limits=plan.usage_limits if plan else {},
        plan_name=plan.name if plan else "Free",
    )


@router.post("/checkout-session", response_model=CheckoutSessionResponse)
def create_checkout_session(
    payload: CheckoutSessionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Creates a billing checkout session (Stripe / Mock simulation)."""
    seed_default_plans(db)
    target_plan = db.query(Plan).filter(Plan.slug == payload.plan_slug).first()
    if not target_plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Plan '{payload.plan_slug}' not found"
        )

    # In production, call stripe.checkout.Session.create(...)
    # In test/dev mode, return mock session URL
    mock_session_id = f"cs_test_{current_user.id}_{int(datetime.now(timezone.utc).timestamp())}"
    mock_url = f"https://checkout.stripe.com/c/pay/{mock_session_id}?plan={payload.plan_slug}"

    return CheckoutSessionResponse(
        checkout_url=mock_url,
        session_id=mock_session_id,
        mode="mock"
    )


@router.post("/upgrade", response_model=SubscriptionOut)
def upgrade_user_plan(
    payload: UpgradePlanRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Directly upgrades user subscription (simulating successful checkout webhook)."""
    seed_default_plans(db)
    target_plan = db.query(Plan).filter(Plan.slug == payload.plan_slug).first()
    if not target_plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Plan '{payload.plan_slug}' not found"
        )

    sub = get_or_create_user_subscription(db, current_user)
    sub.plan_id = target_plan.id
    sub.status = "active"
    sub.provider = "stripe"
    sub.current_period_start = datetime.now(timezone.utc)
    sub.current_period_end = datetime.now(timezone.utc) + timedelta(days=30)
    sub.cancel_at_period_end = False
    sub.updated_at = datetime.now(timezone.utc)

    # Record simulated payment
    if target_plan.price > 0:
        payment = Payment(
            user_id=current_user.id,
            subscription_id=sub.id,
            amount=target_plan.price,
            currency=target_plan.currency,
            status="succeeded",
            provider="stripe",
            transaction_id=f"tx_{int(datetime.now(timezone.utc).timestamp())}",
            created_at=datetime.now(timezone.utc),
        )
        db.add(payment)

    db.commit()
    db.refresh(sub)
    return sub


@router.post("/cancel", response_model=SubscriptionOut)
def cancel_subscription(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Marks subscription to cancel at the end of the current billing cycle."""
    sub = get_or_create_user_subscription(db, current_user)
    sub.cancel_at_period_end = True
    sub.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(sub)
    return sub
