"""
Router for Donation / Support QR Code & Payment Link configuration.

Endpoints:
  GET  /donations/config     - Public/authenticated read of donation QR & link
  PUT  /donations/config     - Admin-only update of donation URL, QR image URL, title, description
  POST /donations/upload-qr  - Admin-only upload of QR code image file
  GET  /donations/qr-image   - Serves uploaded QR code image
"""

from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin_user
from app.core.config import settings
from app.core.database import get_db
from app.models.donation import DonationConfig
from app.models.user import User

router = APIRouter(prefix="/donations", tags=["Donations"])

ALLOWED_QR_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".svg"}


class DonationConfigOut(BaseModel):
    title: str
    description: str
    donation_url: str
    qr_image_url: str


class DonationConfigUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=255)
    description: Optional[str] = Field(default=None, max_length=2000)
    donation_url: Optional[str] = Field(default=None, max_length=1000)
    qr_image_url: Optional[str] = Field(default=None, max_length=1000)


def _get_or_create_config(db: Session) -> DonationConfig:
    cfg = db.query(DonationConfig).first()
    if not cfg:
        cfg = DonationConfig(
            title="Support AI Career Copilot",
            description="This platform is free to use. Scan the QR code or click the link below to support development.",
            donation_url="https://buymeacoffee.com",
            qr_image_url="",
            updated_at=datetime.now(timezone.utc),
        )
        db.add(cfg)
        db.commit()
        db.refresh(cfg)
    return cfg


@router.get("/config", response_model=DonationConfigOut)
def get_donation_config(db: Session = Depends(get_db)):
    """Return the current donation QR code and payment link."""
    cfg = _get_or_create_config(db)
    return DonationConfigOut(
        title=cfg.title,
        description=cfg.description,
        donation_url=cfg.donation_url,
        qr_image_url=cfg.qr_image_url,
    )


@router.put("/config", response_model=DonationConfigOut)
def update_donation_config(
    payload: DonationConfigUpdate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    """Admin-only: Update donation URL, QR code image URL, title, or description."""
    cfg = _get_or_create_config(db)
    if payload.title is not None:
        cfg.title = payload.title.strip()
    if payload.description is not None:
        cfg.description = payload.description.strip()
    if payload.donation_url is not None:
        cfg.donation_url = payload.donation_url.strip()
    if payload.qr_image_url is not None:
        cfg.qr_image_url = payload.qr_image_url.strip()
    cfg.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(cfg)
    return DonationConfigOut(
        title=cfg.title,
        description=cfg.description,
        donation_url=cfg.donation_url,
        qr_image_url=cfg.qr_image_url,
    )


@router.post("/upload-qr", response_model=DonationConfigOut)
async def upload_qr_image(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin_user),
):
    """Admin-only: Upload a QR code image file and set it as the active QR code."""
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_QR_EXTS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported image format '{ext}'. Allowed: {', '.join(sorted(ALLOWED_QR_EXTS))}",
        )

    content = await file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="QR image must be under 5MB.")

    public_dir = Path(settings.STORAGE_LOCAL_DIR) / "public"
    public_dir.mkdir(parents=True, exist_ok=True)
    # Remove any previous qr_code.* files
    for old in public_dir.glob("donation_qr.*"):
        old.unlink(missing_ok=True)

    target_path = public_dir / f"donation_qr{ext}"
    target_path.write_bytes(content)

    cfg = _get_or_create_config(db)
    cfg.qr_image_url = f"/api/v1/donations/qr-image?v={int(datetime.now(timezone.utc).timestamp())}"
    cfg.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(cfg)
    return DonationConfigOut(
        title=cfg.title,
        description=cfg.description,
        donation_url=cfg.donation_url,
        qr_image_url=cfg.qr_image_url,
    )


@router.get("/qr-image")
def get_uploaded_qr_image():
    """Serve the locally uploaded donation QR code image."""
    public_dir = Path(settings.STORAGE_LOCAL_DIR) / "public"
    if public_dir.exists():
        for ext in ALLOWED_QR_EXTS:
            candidate = public_dir / f"donation_qr{ext}"
            if candidate.exists():
                return FileResponse(candidate)
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No uploaded QR image found.")
