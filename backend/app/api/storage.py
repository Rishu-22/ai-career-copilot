"""
FastAPI router for Phase 16: Cloud Storage, Document Uploads & Project ZIP Export.

Endpoints:
  GET    /storage/status                     - Storage configuration & status
  POST   /storage/upload                     - Upload file (resume, avatar, project attachment)
  GET    /storage/download/{file_path:path}  - Download stored file
  DELETE /storage/files/{file_path:path}     - Delete stored file
  GET    /storage/projects/{id}/zip          - Export generated project as downloadable ZIP archive
"""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Response, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
import io
import os

from app.core.config import settings
from app.core.database import get_db
from app.api.deps import get_current_active_user
from app.models.user import User
from app.models.project import Project, ProjectFile
from app.schemas.storage import FileUploadResponse, StorageStatusResponse
from app.services.storage_service import (
    get_storage_provider,
    build_project_zip_archive,
    ALLOWED_EXTENSIONS,
)

router = APIRouter(prefix="/storage", tags=["Storage & Uploads"])


@router.get("/status", response_model=StorageStatusResponse)
def get_storage_status():
    """Returns storage subsystem configuration, allowed extensions, and capacity."""
    return StorageStatusResponse(
        provider=settings.STORAGE_PROVIDER,
        local_dir=settings.STORAGE_LOCAL_DIR,
        max_file_size_mb=settings.STORAGE_MAX_FILE_SIZE_BYTES // (1024 * 1024),
        allowed_extensions=sorted(list(ALLOWED_EXTENSIONS)),
        s3_configured=bool(settings.S3_BUCKET_NAME and settings.AWS_ACCESS_KEY_ID),
    )


@router.post("/upload", response_model=FileUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_file(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_active_user),
):
    """
    Upload a resume document, project file, or avatar image.
    Enforces extension validation, size limit, and path traversal protection.
    """
    file_bytes = await file.read()
    provider = get_storage_provider()

    user_folder = f"user_{current_user.id}"
    upload_result = provider.upload_file(
        file_bytes=file_bytes,
        filename=file.filename or "upload.bin",
        content_type=file.content_type,
        folder=user_folder,
    )
    return FileUploadResponse(**upload_result)


@router.get("/download/{file_path:path}")
def download_file(file_path: str):
    """Download or stream an uploaded file by its relative file key."""
    provider = get_storage_provider()
    content_bytes, content_type = provider.get_file(file_path)
    filename = os.path.basename(file_path)

    return Response(
        content=content_bytes,
        media_type=content_type,
        headers={"Content-Disposition": f'inline; filename="{filename}"'}
    )


@router.delete("/files/{file_path:path}")
def delete_file(
    file_path: str,
    current_user: User = Depends(get_current_active_user),
):
    """Delete an uploaded file."""
    # Ensure user can only delete files in their own folder unless admin
    user_prefix = f"user_{current_user.id}/"
    if not file_path.startswith(user_prefix) and not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Permission denied: You can only delete your own uploaded files."
        )

    provider = get_storage_provider()
    success = provider.delete_file(file_path)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"File '{file_path}' not found."
        )
    return {"message": f"File '{file_path}' deleted successfully."}


@router.get("/projects/{project_id}/zip")
def download_project_zip(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Pack all files of a generated project into a clean, ready-to-run ZIP archive.
    """
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project {project_id} not found."
        )

    if project.user_id != current_user.id and not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Permission denied: You do not have access to this project."
        )

    files = db.query(ProjectFile).filter(ProjectFile.project_id == project_id).all()
    if not files:
        # If project has no individual files recorded yet, add a default README
        files = [{
            "file_path": "README.md",
            "content": f"# {project.title}\n\n{project.description}\n"
        }]

    zip_bytes = build_project_zip_archive(project.title, files)
    zip_filename = f"{project.slug or 'project'}.zip"

    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{zip_filename}"'}
    )
