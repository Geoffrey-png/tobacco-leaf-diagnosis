import threading
from pathlib import Path
from time import perf_counter
from typing import Any

from app.core.logger import get_logger
from app.services.detector import Detector, DetectionBoxResult, DetectionResult, DetectorInfo

logger = get_logger(__name__)


class YoloDetector(Detector):
    """YOLO inference adapter backed by Ultralytics.

    Model loading is deferred to first use (info / detect call) rather than
    happening at import time, so a corrupt weights file won't crash the app.
    """

    def __init__(self, weights_path: Path, output_dir: Path, confidence_threshold: float = 0.25) -> None:
        self.weights_path = weights_path
        self.output_dir = output_dir
        self.confidence_threshold = confidence_threshold
        self._model: Any | None = None
        self._classes: list[str] = []
        self._load_error: str | None = None
        self._loaded: bool = False
        self._lock = threading.Lock()

    def _ensure_loaded(self) -> None:
        """Lazy-load the YOLO model on first access (thread-safe)."""
        if self._loaded:
            return
        with self._lock:
            if self._loaded:
                return
            self._load_model()
            self._loaded = True

    def info(self) -> DetectorInfo:
        self._ensure_loaded()
        if not self.weights_path.exists():
            return DetectorInfo(
                loaded=False,
                status="not_loaded",
                model_name=None,
                classes=[],
                message="模型权重尚未放入 models/best.pt，当前系统只保存上传记录。",
            )

        if self._model is None:
            return DetectorInfo(
                loaded=False,
                status="load_failed",
                model_name=self.weights_path.name,
                classes=[],
                message=f"模型权重存在，但加载失败：{self._load_error or '未知错误'}",
            )

        return DetectorInfo(
            loaded=True,
            status="loaded",
            model_name=self.weights_path.name,
            classes=self._classes,
            message=f"YOLO 模型已加载，置信度阈值 {self.confidence_threshold:.2f}。",
        )

    def detect(self, image_path: Path) -> DetectionResult:
        self._ensure_loaded()
        if not self.weights_path.exists():
            return DetectionResult(
                status="pending_model",
                result_code="model_not_ready",
                message="图片已保存，模型权重尚未放入 models/best.pt，等待后续模型检测。",
            )

        if self._model is None:
            return DetectionResult(
                status="failed",
                result_code="model_load_failed",
                message=f"模型加载失败，无法完成检测：{self._load_error or '未知错误'}",
            )

        started = perf_counter()
        try:
            results = self._model.predict(
                source=str(image_path),
                conf=self.confidence_threshold,
                verbose=False,
            )
            result = results[0]
            boxes = self._to_detection_boxes(result)
            output_path = self._result_image_path(image_path)
            self.output_dir.mkdir(parents=True, exist_ok=True)
            result.save(filename=str(output_path))
            inference_ms = (perf_counter() - started) * 1000
        except Exception as exc:
            return DetectionResult(
                status="failed",
                result_code="inference_failed",
                message="模型推理失败，请稍后重试。",
            )

        box_count = len(boxes)
        return DetectionResult(
            status="completed",
            result_code="detected",
            message=f"检测完成，共返回 {box_count} 个检测框。",
            risk_level="attention" if box_count else "none",
            boxes=boxes,
            output_path=output_path,
            inference_ms=round(inference_ms, 2),
        )

    def _load_model(self) -> None:
        if not self.weights_path.exists():
            return

        try:
            from ultralytics import YOLO

            self._model = YOLO(str(self.weights_path))
            self._classes = self._extract_class_names(self._model.names)
        except Exception as exc:
            self._model = None
            self._classes = []
            self._load_error = str(exc)
            logger.error(
                "model_load_failed",
                extra={"weights": str(self.weights_path)},
                exc_info=True,
            )

    def _extract_class_names(self, names: Any) -> list[str]:
        if isinstance(names, dict):
            return [str(names[index]) for index in sorted(names)]
        if isinstance(names, list):
            return [str(name) for name in names]
        return []

    def _to_detection_boxes(self, result: Any) -> list[DetectionBoxResult]:
        converted: list[DetectionBoxResult] = []
        names = self._extract_class_names(getattr(result, "names", self._classes))

        for box in result.boxes:
            x1, y1, x2, y2 = [float(value) for value in box.xyxy[0].tolist()]
            class_id = int(box.cls[0].item())
            confidence = float(box.conf[0].item())
            label = names[class_id] if 0 <= class_id < len(names) else str(class_id)
            converted.append(
                DetectionBoxResult(
                    label=label,
                    confidence=round(confidence, 6),
                    x=round(x1, 2),
                    y=round(y1, 2),
                    width=round(max(x2 - x1, 0.0), 2),
                    height=round(max(y2 - y1, 0.0), 2),
                )
            )

        return converted

    def _result_image_path(self, image_path: Path) -> Path:
        return self.output_dir / f"{image_path.stem}_detected.jpg"
