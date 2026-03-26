"""
inference/pipeline.py —— 推理编排主逻辑

流程：
  1. base64/bytes 解码 → PIL Image
  2. CLS 模型分类
  3a. 置信度 >= 阈值 → DET 模型检测 → 映射 → AnalyzeResponse (model_source="yolo")
  3b. 置信度 <  阈值 → LLM API    → 解析 → AnalyzeResponse (model_source="llm")

全局单例通过 get_pipeline() 获取，由 FastAPI lifespan 预热。
"""

from __future__ import annotations

import io
import logging
from pathlib import Path

from PIL import Image

from api.schemas import AnalyzeResponse, DetectionBoxSchema, DetectionItem
from inference.classifier import Classifier
from inference.detector import Detector
from inference.mapper import map_detections_to_page_info
from models import DetectionBox, PageInfo
from settings import CLS_CONF_THRESH, CLS_MODEL_BASE, DET_MODEL_BASE

logger = logging.getLogger(__name__)

_pipeline: InferencePipeline | None = None


class InferencePipeline:
    """推理流水线（线程安全：模型权重只读，无可变状态）。"""

    def __init__(self) -> None:
        service_dir = Path(__file__).parent.parent
        self.classifier = Classifier(service_dir / CLS_MODEL_BASE)
        self.detector   = Detector(service_dir / DET_MODEL_BASE)

        # 延迟导入以避免循环依赖
        from llm.client import LLMClient
        self.llm_client = LLMClient()

        logger.info("InferencePipeline 初始化完成")

    def analyze(self, image_bytes: bytes, run_det: bool = True) -> AnalyzeResponse:
        """
        分析图片，返回统一结构的 AnalyzeResponse。

        Args:
            image_bytes: 原始图片字节（JPG / PNG）
            run_det:     是否执行目标检测（False 时 detections 为空列表）
        """
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")

        # ── 1. 页面分类 ──────────────────────────────────────
        page_class, confidence = self.classifier.predict(image)
        logger.debug("CLS → %s  conf=%.3f", page_class.name, confidence)

        # ── 2a. 高置信度：YOLO 路径 ──────────────────────────
        if confidence >= CLS_CONF_THRESH:
            detections = self.detector.predict(image) if run_det else []
            page_info  = map_detections_to_page_info(page_class, detections)

            return AnalyzeResponse(
                page_class=page_class.name,
                class_confidence=confidence,
                page_info=self._serialize_page_info(page_info),
                detections=[
                    DetectionItem(
                        label=d.det_class.name,
                        label_index=d.det_class.value,
                        box=list(d.box),
                        confidence=d.confidence,
                    )
                    for d in detections
                ],
                model_source="yolo",
            )

        # ── 2b. 低置信度：LLM 回退 ───────────────────────────
        logger.info(
            "CLS 置信度 %.3f < %.3f，回退大模型", confidence, CLS_CONF_THRESH
        )
        return self.llm_client.analyze(image, cls_confidence=confidence)

    # ── 工具方法 ─────────────────────────────────────────────

    @staticmethod
    def _serialize_page_info(
        page_info: PageInfo,
    ) -> dict[str, DetectionBoxSchema | None]:
        """将 PageInfo 子类实例序列化为 Pydantic schema 字典。"""
        result: dict[str, DetectionBoxSchema | None] = {}
        for field_name, value in vars(page_info).items():
            if isinstance(value, DetectionBox):
                result[field_name] = DetectionBoxSchema(
                    crop_box=list(value.crop_box) if value.crop_box else None,
                    normalized_text=value.normalized_text,
                )
            else:
                result[field_name] = None
        return result


def get_pipeline() -> InferencePipeline:
    """返回全局单例，首次调用时初始化（模型加载）。"""
    global _pipeline
    if _pipeline is None:
        _pipeline = InferencePipeline()
    return _pipeline

