"""
settings.py —— 全局配置
所有路径、分辨率、训练超参数均在此定义。
"""

import os
from pathlib import Path

# ── 项目根目录 ──────────────────────────────────────────────
ROOT = Path(__file__).parent.parent

# ── scrcpy 截图分辨率 ────────────────────────────────────────
#IMG_WIDTH  = 255   # 像素
#IMG_HEIGHT = 567   # 像素


# ── 预训练权重────────────────────────────
_service_dir = Path(__file__).parent
CLS_MODEL_BASE = os.getenv("CLS_MODEL_BASE", _service_dir / "cls_v13_douyin_best.pt")
DET_MODEL_BASE = os.getenv("DET_MODEL_BASE", _service_dir / "det_v13_douyin_best.pt")


# ── 推理置信度阈值 ───────────────────────────────────────────
CLS_CONF_THRESH = 0.6   # 页面分类置信度阈值
DET_CONF_THRESH = 0.5   # 目标检测置信度阈值


# ── 大模型 API 配置（低置信度时回退）────────────────────────
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
LLM_API_KEY  = os.getenv("LLM_API_KEY",  "")
LLM_MODEL    = os.getenv("LLM_MODEL",    "gpt-4o")

