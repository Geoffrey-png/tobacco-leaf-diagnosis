from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class DetectionBox(BaseModel):
    label: str
    confidence: float = Field(ge=0, le=1)
    x: float = Field(ge=0)
    y: float = Field(ge=0)
    width: float = Field(ge=0)
    height: float = Field(ge=0)


class DetectionRead(BaseModel):
    id: int
    original_filename: str
    stored_filename: str
    content_type: str
    image_url: str
    output_url: str | None
    status: Literal["pending_model", "completed", "failed"]
    message: str
    risk_level: str
    result_code: str
    boxes: list[DetectionBox]
    inference_ms: float | None
    created_at: datetime
    updated_at: datetime


class DetectionList(BaseModel):
    items: list[DetectionRead]
    total: int


class ModelInfo(BaseModel):
    loaded: bool
    status: str
    model_name: str | None
    classes: list[str]
    message: str
