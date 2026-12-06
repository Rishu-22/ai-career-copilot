from sqlalchemy import Column, Integer, String, Text, DateTime
from datetime import datetime, timezone
from app.core.database import Base


class DonationConfig(Base):
    __tablename__ = "donation_configs"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), default="Support AI Career Copilot", nullable=False)
    description = Column(
        Text,
        default="This platform is free to use. If it helped your career, consider supporting via the QR code or link below.",
        nullable=False,
    )
    donation_url = Column(String(1000), default="https://buymeacoffee.com", nullable=False)
    qr_image_url = Column(String(1000), default="", nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
