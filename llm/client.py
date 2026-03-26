"""
llm/client.py —— 大模型 API 客户端（OpenAI 兼容接口）

仅在 CLS 置信度低于阈值时调用，同时返回页面分类和元素文字。

期望大模型返回 JSON：
{
  "page_class": "<PageClass.name>",
  "page_info": {
    "<field_name>": { "text": "<识别文字或null>" },
    ...
  }
}
"""

from __future__ import annotations

import base64
import io
import json
import logging

from openai import OpenAI
from PIL import Image

from api.schemas import AnalyzeResponse, DetectionBoxSchema
from inference.mapper import FIELD_MAPPING, PAGE_INFO_CLASS_MAP
from labels import PageClass
from models import DetectionBox
from settings import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL

logger = logging.getLogger(__name__)

# ── Prompt ───────────────────────────────────────────────────

_PAGE_CLASS_NAMES = [c.name for c in PageClass]

_SYSTEM_PROMPT = f"""\
你是一个抖音 APP 页面分析助手。
给定一张手机截图，你需要完成两件事：
1. 识别当前页面的类型，从以下枚举值中选择一个：{_PAGE_CLASS_NAMES}
2. 识别页面中各关键元素的文字内容。

请严格按如下 JSON 格式返回，不要添加任何额外说明：
{{
  "page_class": "<枚举名>",
  "page_info": {{
    "<字段名>": {{"text": "<文字内容或null>"}},
    ...
  }}
}}
"""


class LLMClient:
    """OpenAI 兼容的大模型视觉分析客户端。"""

    def __init__(self) -> None:
        self.client = OpenAI(base_url=LLM_BASE_URL, api_key=LLM_API_KEY)
        self.model  = LLM_MODEL

    def analyze(self, image: Image.Image, cls_confidence: float) -> AnalyzeResponse:
        """
        用大模型分析图片，返回与 YOLO 路径相同结构的 AnalyzeResponse。

        Args:
            image:          待分析图片
            cls_confidence: YOLO CLS 置信度（透传到响应，便于调用方判断）
        """
        img_b64 = self._encode_image(image)

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": [
                            {
                                "type":      "image_url",
                                "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"},
                            },
                            {"type": "text", "text": "请分析这张截图。"},
                        ],
                    },
                ],
            )
            raw = json.loads(response.choices[0].message.content)
        except Exception as exc:
            logger.error("LLM API 调用失败：%s", exc)
            raw = {}

        return self._build_response(raw, cls_confidence)

    # ── 私有方法 ─────────────────────────────────────────────

    @staticmethod
    def _encode_image(image: Image.Image) -> str:
        buf = io.BytesIO()
        image.save(buf, format="JPEG")
        return base64.b64encode(buf.getvalue()).decode()

    @staticmethod
    def _build_response(raw: dict, cls_confidence: float) -> AnalyzeResponse:
        page_class_name = raw.get("page_class", PageClass.OtherPageInfo.name)
        try:
            page_class = PageClass[page_class_name]
        except KeyError:
            page_class = PageClass.OtherPageInfo

        field_map      = FIELD_MAPPING.get(page_class, {})
        raw_page_info  = raw.get("page_info", {})

        page_info: dict[str, DetectionBoxSchema | None] = {}
        for field_name in field_map:
            entry = raw_page_info.get(field_name)
            page_info[field_name] = DetectionBoxSchema(
                normalized_text=entry.get("text") if isinstance(entry, dict) else None
            )

        return AnalyzeResponse(
            page_class=page_class.name,
            class_confidence=cls_confidence,
            page_info=page_info,
            detections=[],
            model_source="llm",
        )

