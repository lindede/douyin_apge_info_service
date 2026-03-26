"""
inference/classifier.py —— YOLO 分类模型封装（yolo11n-cls）

输入：PIL.Image
输出：(PageClass, confidence: float)
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image
from ultralytics import YOLO

from labels import PageClass
from settings import CLS_CONF_THRESH


class Classifier:
    """yolo11n-cls 页面分类模型封装。"""

    def __init__(self, model_path: str | Path) -> None:
        self.model = YOLO(str(model_path))
        self.conf_thresh = CLS_CONF_THRESH

    def predict(self, image: Image.Image) -> tuple[PageClass, float]:
        """
        对图片进行页面分类。

        Returns:
            page_class: 识别到的页面类型
            confidence: 对应置信度（0~1）
        """
        results = self.model(image, verbose=False)
        probs = results[0].probs
        top1_idx = int(probs.top1)
        top1_conf = float(probs.top1conf)
        return PageClass.from_name(results[0].names[top1_idx]), top1_conf

