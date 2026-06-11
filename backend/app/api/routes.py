import json
import os
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.logger import get_logger
from app.db.session import get_db
from app.models.detection import DetectionRecord, DetectionStatus
from app.schemas.detection import DetectionList, DetectionRead, ModelInfo
from app.services.detector import Detector
from app.services.storage import save_upload_file
from app.services.yolo_detector import YoloDetector

logger = get_logger(__name__)

router = APIRouter()
settings = get_settings()

# Lazy-initialised detector — avoids blocking app startup or crashing on import
_detector: Detector | None = None


def get_detector() -> Detector:
    """Return the singleton detector, creating it on first access."""
    global _detector
    if _detector is None:
        _detector = YoloDetector(
            weights_path=settings.model_weights_path,
            output_dir=settings.output_dir,
            confidence_threshold=settings.detection_confidence,
        )
    return _detector


def detection_to_read(record: DetectionRecord) -> DetectionRead:
    try:
        boxes: list[dict[str, Any]] = json.loads(record.boxes_json or "[]")
    except json.JSONDecodeError:
        boxes = []
    _base = get_settings().base_url.rstrip("/")
    image_url = f"{_base}/api/files/uploads/{Path(record.image_path).name}"
    output_url = f"{_base}/api/files/outputs/{Path(record.output_path).name}" if record.output_path else None
    return DetectionRead(
        id=record.id,
        original_filename=record.original_filename,
        stored_filename=record.stored_filename,
        content_type=record.content_type,
        image_url=image_url,
        output_url=output_url,
        status=record.status.value,
        message=record.message,
        risk_level=record.risk_level,
        result_code=record.result_code,
        boxes=boxes,
        inference_ms=record.inference_ms,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "tobacco-detection-api"}


@router.get("/model/info", response_model=ModelInfo)
def model_info() -> ModelInfo:
    info = get_detector().info()
    return ModelInfo(
        loaded=info.loaded,
        status=info.status,
        model_name=info.model_name,
        classes=info.classes,
        message=info.message,
    )


@router.post("/detect", response_model=DetectionRead, status_code=status.HTTP_201_CREATED)
def detect_image(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> DetectionRead:
    # --- H-9: Early size guard before reading the full body ---
    file_size: int | None = getattr(file, "size", None)
    if file_size is not None and file_size > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"图片大小超过限制 ({settings.max_upload_mb} MB)。",
        )

    stored_filename: str | None = None
    image_path: Path | None = None

    try:
        # 1. Persist upload
        stored_filename, image_path = save_upload_file(file, settings)

        # 2. Run inference (lazy-loads model on first call)
        result = get_detector().detect(image_path)
        boxes = [box.__dict__ for box in result.boxes]

        # 3. Create DB record
        record = DetectionRecord(
            original_filename=file.filename or stored_filename,
            stored_filename=stored_filename,
            content_type=file.content_type or "application/octet-stream",
            image_path=str(image_path),
            output_path=str(result.output_path) if result.output_path else None,
            status=DetectionStatus(result.status),
            message=result.message,
            risk_level=result.risk_level,
            result_code=result.result_code,
            boxes_json=json.dumps(boxes, ensure_ascii=False),
            inference_ms=result.inference_ms,
        )
        db.add(record)
        db.commit()   # ← H-4: now guarded by outer try/except
        db.refresh(record)
        logger.info(
            "detection_completed",
            extra={
                "upload_filename": stored_filename,
                "boxes": len(boxes),
                "inference_ms": result.inference_ms,
                "risk_level": result.risk_level,
            },
        )
        return detection_to_read(record)

    except HTTPException:
        # Re-raise known HTTP errors (e.g. bad content-type, too-large file)
        raise

    except Exception:
        logger.exception(
            "detection_failed",
            extra={
                "stored_filename": stored_filename or "unknown",
            },
        )
        # --- C-2: Roll back partial DB work ---
        try:
            db.rollback()
        except Exception:
            pass  # best-effort

        # --- C-2: Clean up orphan file on disk ---
        if image_path is not None and image_path.exists():
            try:
                image_path.unlink(missing_ok=True)
            except OSError:
                pass

        # --- H-5: Generic message, no internal details leaked ---
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="检测服务内部错误，请稍后重试。",
        )


@router.get("/detections", response_model=DetectionList)
def list_detections(
    limit: int = 20,
    offset: int = 0,
    db: Session = Depends(get_db),
) -> DetectionList:
    safe_limit = min(max(limit, 1), 100)
    safe_offset = max(offset, 0)
    total = db.scalar(select(func.count()).select_from(DetectionRecord)) or 0
    records = db.scalars(
        select(DetectionRecord)
        .order_by(desc(DetectionRecord.created_at))
        .offset(safe_offset)
        .limit(safe_limit)
    ).all()
    return DetectionList(items=[detection_to_read(record) for record in records], total=total)


@router.get("/detections/{detection_id}", response_model=DetectionRead)
def get_detection(detection_id: int, db: Session = Depends(get_db)) -> DetectionRead:
    record = db.get(DetectionRecord, detection_id)
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="检测记录不存在。")
    return detection_to_read(record)


@router.get("/files/{category}/{filename}")
def serve_file(
    category: str,
    filename: str,
    settings: Settings = Depends(get_settings),
):
    """Serve uploaded / output images through a controlled API endpoint.

    Replaces the previous direct StaticFiles mount to prevent unauthenticated
    directory listing and arbitrary file access.
    """
    if category not in ("uploads", "outputs"):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="无效的文件类别。",
        )

    # Strip any directory components to prevent path-traversal
    safe_name = Path(filename).name
    if not safe_name or safe_name != filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="无效的文件名。",
        )

    base_dir = settings.upload_dir if category == "uploads" else settings.output_dir
    file_path = (base_dir / safe_name).resolve()

    # Double-check the resolved path is still inside the intended directory
    if not str(file_path).startswith(str(base_dir.resolve())):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="禁止访问该路径。",
        )

    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文件不存在。",
        )

    return FileResponse(file_path)
