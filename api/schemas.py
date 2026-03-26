"""
api/schemas.py —— Pydantic 请求/响应模型定义

接口同时声明 base64 和 multipart 两种图片输入字段，当前实现仅处理 base64。
"""

from __future__ import annotations

from typing import Optional
from pydantic import BaseModel, Field


# ── 请求 ────────────────────────────────────────────────────

class AnalyzeRequest(BaseModel):
    """分析请求体（当前实现：base64 图片）"""
    image_base64: str = Field(..., description="Base64 编码的图片（JPG/PNG）")
    run_det: bool = Field(True, description="是否运行目标检测（false 时只返回页面分类）")


# ── 响应子结构 ───────────────────────────────────────────────

class DetectionBoxSchema(BaseModel):
    """单个检测框信息"""
    crop_box: Optional[list[int]] = Field(
        None, description="检测框坐标 [x1, y1, x2, y2]（像素，左上原点）"
    )
    normalized_text: Optional[str] = Field(
        None, description="框内文字（YOLO 路径为 null，LLM 路径由大模型返回）"
    )


class DetectionItem(BaseModel):
    """单个目标检测结果"""
    label: str       = Field(..., description="DetClass 名称")
    label_index: int = Field(..., description="DetClass 整数索引")
    box: list[int]   = Field(..., description="检测框 [x1, y1, x2, y2]")
    confidence: float = Field(..., description="检测置信度")


# ── 主响应 ───────────────────────────────────────────────────

class AnalyzeResponse(BaseModel):
    """分析响应体"""
    page_class: str       = Field(..., description="页面分类名称（PageClass.name）")
    class_confidence: float = Field(..., description="分类置信度（0~1）")
    page_info: dict[str, Optional[DetectionBoxSchema]] = Field(
        ..., description="页面元素信息（字段与对应 PageInfo 子类一致）"
    )
    detections: list[DetectionItem] = Field(
        ..., description="全部目标检测结果（YOLO 路径；LLM 路径为空列表）"
    )
    model_source: str = Field(..., description="推理来源：'yolo' 或 'llm'")


# ── 辅助接口响应 ─────────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str
    version: str


class ClassInfo(BaseModel):
    index: int
    name: str


class ClassesResponse(BaseModel):
    classes: list[ClassInfo]


class LabelsResponse(BaseModel):
    labels: list[ClassInfo]

