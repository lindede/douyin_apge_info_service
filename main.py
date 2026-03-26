"""
main.py —— 抖音页面信息检测服务入口

启动命令：
  uvicorn main:app --host 0.0.0.0 --port 8000 --workers 1

注意：YOLO 模型非线程安全，建议 workers=1；
      如需多进程并发请在 Nginx/负载均衡层做多实例调度。
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from api.routes import router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期：启动时预热模型，避免首次请求延迟。"""
    from inference.pipeline import get_pipeline
    logger.info("正在加载推理模型...")
    get_pipeline()
    logger.info("模型加载完成，服务就绪。")
    yield
    logger.info("服务关闭。")


app = FastAPI(
    title="抖音页面信息检测服务",
    description=(
        "接受手机截图，通过 YOLO 模型（或大模型兜底）输出页面分类与元素检测结果。\n\n"
        "- 主接口：`POST /v1/analyze`（base64 图片）\n"
        "- 文件上传：`POST /v1/analyze/upload`\n"
        "- 健康检查：`GET /v1/health`"
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(router, prefix="/v1")

