from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import datetime, timezone, timedelta
from app.core.database import get_db
from app.core.security import hash_password, verify_password, create_access_token, decode_access_token
from app.models.user import User
from app.models.profile import Profile
from app.models.subscription import Plan, Subscription, Usage
from app.schemas.user import UserCreate, UserLogin, UserOut, Token, PasswordChange, PasswordResetRequest, PasswordResetConfirm
from app.api.deps import get_current_active_user

router = APIRouter(prefix="/auth", tags=["Authentication"])

def get_or_create_default_plan(db: Session) -> Plan:
    plan = db.query(Plan).filter(Plan.slug == "free").first()
    if not plan:
        plan = Plan(
            name="Free Tier",
            slug="free",
            price=0.0,
            currency="USD",
            interval="monthly",
            usage_limits={
                "job_analyses_per_month": 5,
                "resume_generations_per_month": 3,
                "project_generations_per_month": 1,
                "mock_interviews_per_month": 2
            },
            features=[
                "5 AI Job Analyses / month",
                "3 ATS Resume Optimizations",
                "1 Full AI Project Generator",
                "2 Mock Technical Interviews",
                "Standard ATS Export"
            ],
            is_active=True
        )
        db.add(plan)
        db.commit()
        db.refresh(plan)
    return plan

@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
def register(user_in: UserCreate, db: Session = Depends(get_db)):
    # Check existing user
    existing = db.query(User).filter(User.email == user_in.email.lower().strip()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email address already exists."
        )
    
    # Create user
    user = User(
        email=user_in.email.lower().strip(),
        hashed_password=hash_password(user_in.password),
        full_name=user_in.full_name.strip(),
        is_active=True,
        is_verified=True,  # Default active for fast onboarding
        is_admin=False
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # Initialize associated Profile
    profile = Profile(
        user_id=user.id,
        headline="Aspiring Tech Professional",
        current_role="Student / Professional",
        target_role="Full Stack Engineer",
        career_goals=["Land a high-impact engineering role", "Master production AI pipelines"],
        years_of_experience=1.0,
        career_readiness_score=45.0,
        ats_readiness_score=50.0,
        interview_readiness_score=40.0
    )
    db.add(profile)

    # Initialize Subscription & Usage
    free_plan = get_or_create_default_plan(db)
    subscription = Subscription(
        user_id=user.id,
        plan_id=free_plan.id,
        status="active",
        provider="system",
        current_period_start=datetime.now(timezone.utc),
        current_period_end=datetime.now(timezone.utc) + timedelta(days=365)
    )
    db.add(subscription)

    current_month = datetime.now(timezone.utc).strftime("%Y-%m")
    usage = Usage(
        user_id=user.id,
        month_year=current_month,
        job_analyses_count=0,
        resume_generations_count=0,
        project_generations_count=0,
        interview_sessions_count=0
    )
    db.add(usage)
    db.commit()

    # Generate token
    token = create_access_token(subject=user.id, claims={"email": user.email, "name": user.full_name})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": user
    }

@router.post("/login", response_model=Token)
def login(credentials: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == credentials.email.lower().strip()).first()
    if not user or not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password."
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User account is deactivated."
        )

    token = create_access_token(subject=user.id, claims={"email": user.email, "name": user.full_name})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": user
    }

@router.post("/login/oauth2", response_model=Token)
def login_oauth2(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """OAuth2 password form compatible endpoint for Swagger UI & automated tools"""
    user = db.query(User).filter(User.email == form_data.username.lower().strip()).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password."
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User account is deactivated.")

    token = create_access_token(subject=user.id, claims={"email": user.email, "name": user.full_name})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": user
    }

@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_active_user)):
    return current_user

@router.post("/logout")
def logout(current_user: User = Depends(get_current_active_user)):
    return {"message": "Successfully logged out. Please clear authorization credentials."}

@router.post("/change-password")
def change_password(data: PasswordChange, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    if not verify_password(data.current_password, current_user.hashed_password):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password does not match.")
    
    current_user.hashed_password = hash_password(data.new_password)
    db.commit()
    return {"message": "Password changed successfully."}

@router.post("/forgot-password")
def forgot_password(data: PasswordResetRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email.lower().strip()).first()
    if not user:
        # Avoid user enumeration by returning standard response
        return {"message": "If this email is registered, password reset instructions have been generated."}
    
    # Generate temporary password reset token valid for 30 minutes
    reset_token = create_access_token(subject=user.id, expires_delta=timedelta(minutes=30), claims={"type": "pwd_reset"})
    return {
        "message": "Password reset token generated.",
        "reset_token": reset_token  # Provided for seamless API and development testing
    }

@router.post("/reset-password")
def reset_password(data: PasswordResetConfirm, db: Session = Depends(get_db)):
    payload = decode_access_token(data.token)
    if not payload or payload.get("type") != "pwd_reset":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired reset token.")
    
    user_id = payload.get("sub")
    user = db.query(User).filter(User.id == int(user_id)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    
    user.hashed_password = hash_password(data.new_password)
    db.commit()
    return {"message": "Password reset successful. You may now log in with your new password."}
