import shutil
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile, status

from app.core.config import Settings


def ensure_storage_dirs(settings: Settings) -> None:
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    settings.output_dir.mkdir(parents=True, exist_ok=True)
    settings.model_dir.mkdir(parents=True, exist_ok=True)


def _validate_image_content(file: UploadFile) -> None:
    """Validate file content by checking magic bytes (not just MIME type).

    Prevents attackers from uploading malicious files disguised as images.
    """
    try:
        header = file.file.read(16)
        file.file.seek(0)  # Reset so save_upload_file can read from start
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="无法读取文件内容，请确认文件是有效的图片。",
        )

    if len(header) < 4:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="文件内容为空或格式无效。",
        )

    # JPEG: FF D8 FF
    if header[:3] == b"\xff\xd8\xff":
        return
    # PNG: 89 50 4E 47 0D 0A 1A 0A
    if header[:8] == b"\x89PNG\r\n\x1a\n":
        return
    # WebP: RIFF....WEBP
    if header[:4] == b"RIFF" and len(header) >= 12 and header[8:12] == b"WEBP":
        return
    # BMP: 42 4D
    if header[:2] == b"BM":
        return

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="文件内容不是有效的图片格式，仅支持 JPEG/PNG/WebP/BMP。",
    )


def save_upload_file(file: UploadFile, settings: Settings) -> tuple[str, Path]:
    # Content-type check (first layer)
    if file.content_type not in settings.allowed_image_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="仅支持 jpg、png、webp、bmp 图片文件。",
        )

    # Magic-bytes check (second layer — real content validation)
    _validate_image_content(file)

    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in {".jpg", ".jpeg", ".png", ".webp", ".bmp"}:
        suffix = ".jpg"

    stored_filename = f"{uuid4().hex}{suffix}"
    destination = settings.upload_dir / stored_filename
    destination.parent.mkdir(parents=True, exist_ok=True)
    max_bytes = settings.max_upload_mb * 1024 * 1024
    written = 0

    with destination.open("wb") as buffer:
        while chunk := file.file.read(1024 * 1024):
            written += len(chunk)
            if written > max_bytes:
                buffer.close()
                destination.unlink(missing_ok=True)
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"图片不能超过 {settings.max_upload_mb} MB。",
                )
            buffer.write(chunk)

    return stored_filename, destination


def copy_result_image(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, destination)
