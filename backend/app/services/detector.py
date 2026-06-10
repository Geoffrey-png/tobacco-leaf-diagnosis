from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class DetectionBoxResult:
    label: str
    confidence: float
    x: float
    y: float
    width: float
    height: float


@dataclass
class DetectionResult:
    status: str
    result_code: str
    message: str
    risk_level: str = "unknown"
    boxes: list[DetectionBoxResult] = field(default_factory=list)
    output_path: Path | None = None
    inference_ms: float | None = None


@dataclass
class DetectorInfo:
    loaded: bool
    status: str
    model_name: str | None
    classes: list[str]
    message: str


class Detector(ABC):
    @abstractmethod
    def info(self) -> DetectorInfo:
        raise NotImplementedError

    @abstractmethod
    def detect(self, image_path: Path) -> DetectionResult:
        raise NotImplementedError


class PlaceholderDetector(Detector):
    def info(self) -> DetectorInfo:
        return DetectorInfo(
            loaded=False,
            status="not_loaded",
            model_name=None,
            classes=[],
            message="模型尚未训练或加载，当前系统只保存上传记录。",
        )

    def detect(self, image_path: Path) -> DetectionResult:
        return DetectionResult(
            status="pending_model",
            result_code="model_not_ready",
            message="图片已保存，模型尚未训练或加载，等待后续模型检测。",
        )
