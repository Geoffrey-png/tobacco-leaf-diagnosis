import json
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.models.detection import DetectionRecord, DetectionStatus
from app.schemas.detection import DetectionList, DetectionRead, ModelInfo
from app.services.detector import Detector
from app.services.storage import save_upload_file
from app.services.yolo_detector import YoloDetector

router = APIRouter()
settings = get_settings()
detector: Detector = YoloDetector(
    weights_path=settings.model_weights_path,
    output_dir=settings.output_dir,
    confidence_threshold=settings.detection_confidence,
)


def detection_to_read(record: DetectionRecord) -> DetectionRead:
    boxes = json.loads(record.boxes_json or "[]")
    image_url = f"/uploads/{Path(record.image_path).name}"
    output_url = f"/outputs/{Path(record.output_path).name}" if record.output_path else None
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
    info = detector.info()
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
    stored_filename, image_path = save_upload_file(file, settings)
    result = detector.detect(image_path)
    boxes = [box.__dict__ for box in result.boxes]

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
    db.commit()
    db.refresh(record)
    return detection_to_read(record)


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
