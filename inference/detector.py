"""
inference/detector.py —— YOLO 目标检测模型封装（yolo11n）

输入：PIL.Image
输出：list[DetectionResult]
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PIL import Image
from ultralytics import YOLO

from labels import DetClass
from settings import DET_CONF_THRESH


@dataclass
class DetectionResult:
    """单个目标检测结果（内部流转使用）"""
    det_class: DetClass
    box: tuple[int, int, int, int]   # (x1, y1, x2, y2) 像素坐标
    confidence: float


class Detector:
    """yolo11n 目标检测模型封装。"""

    def __init__(self, model_path: str | Path) -> None:
        self.model = YOLO(str(model_path))
        self.conf_thresh = DET_CONF_THRESH

    def predict(self, image: Image.Image) -> list[DetectionResult]:
        """
        对图片进行目标检测。

        Returns:
            检测到的目标列表，按置信度从高到低排序。
        """
        results = self.model(image, conf=self.conf_thresh, verbose=False)
        detections: list[DetectionResult] = []
        for box in results[0].boxes:
            cls_idx = int(box.cls[0])
            conf    = float(box.conf[0])
            x1, y1, x2, y2 = (int(v) for v in box.xyxy[0])
            detections.append(
                DetectionResult(
                    det_class=DetClass.from_index(cls_idx),
                    box=(x1, y1, x2, y2),
                    confidence=conf,
                )
            )
        detections.sort(key=lambda d: d.confidence, reverse=True)
        return detections

