"""
Pydantic schemas for Phase 16: Cloud Storage & Uploads.
"""

from pydantic import BaseModel, ConfigDict
from typing import List, Optional


class FileUploadResponse(BaseModel):
    file_key: str
    filename: str
    size_bytes: int
    content_type: str
    storage_provider: str
    url: str


class StorageStatusResponse(BaseModel):
    provider: str
    local_dir: str
    max_file_size_mb: int
    allowed_extensions: List[str]
    s3_configured: bool
