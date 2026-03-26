"""
api/routes.py —— FastAPI 路由定义

端点列表：
  POST /v1/analyze          主分析接口（base64 图片）
  POST /v1/analyze/upload   主分析接口（multipart 文件，接口声明，当前实现）
  GET  /v1/health           健康检查
  GET  /v1/classes          返回所有 PageClass 定义
  GET  /v1/labels           返回所有 DetClass 定义
"""

from __future__ import annotations

import base64
import binascii

from fastapi import APIRouter, File, HTTPException, UploadFile, status

from api.schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    ClassesResponse,
    ClassInfo,
    HealthResponse,
    LabelsResponse,
)
from inference.pipeline import get_pipeline
from labels import DetClass, PageClass

router = APIRouter()

_VERSION = "1.0.0"


# ── 主分析接口：base64 ───────────────────────────────────────

@router.post(
    "/analyze",
    response_model=AnalyzeResponse,
    summary="页面分析（base64 图片）",
)
def analyze(request: AnalyzeRequest) -> AnalyzeResponse:
    """
    接受 base64 编码的图片，返回页面分类和元素检测结果。
    """
    try:
        image_bytes = base64.b64decode(request.image_base64)
    except (binascii.Error, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"image_base64 解码失败：{exc}",
        )

    return get_pipeline().analyze(image_bytes, run_det=request.run_det)


# ── 主分析接口：multipart upload（接口声明，当前实现）─────────

@router.post(
    "/analyze/upload",
    response_model=AnalyzeResponse,
    summary="页面分析（文件上传）",
)
def analyze_upload(
    file: UploadFile = File(..., description="图片文件（JPG/PNG）"),
    run_det: bool = True,
) -> AnalyzeResponse:
    """
    接受 multipart/form-data 上传的图片，返回页面分类和元素检测结果。
    """
    image_bytes = file.file.read()
    if not image_bytes:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="上传文件为空",
        )
    return get_pipeline().analyze(image_bytes, run_det=run_det)


# ── 辅助接口 ─────────────────────────────────────────────────

@router.get(
    "/health",
    response_model=HealthResponse,
    summary="健康检查",
)
def health() -> HealthResponse:
    return HealthResponse(status="ok", version=_VERSION)


@router.get(
    "/classes",
    response_model=ClassesResponse,
    summary="获取所有页面分类定义",
)
def get_classes() -> ClassesResponse:
    return ClassesResponse(
        classes=[ClassInfo(index=c.value, name=c.name) for c in PageClass]
    )


@router.get(
    "/labels",
    response_model=LabelsResponse,
    summary="获取所有检测标签定义",
)
def get_labels() -> LabelsResponse:
    return LabelsResponse(
        labels=[ClassInfo(index=c.value, name=c.name) for c in DetClass]
    )

