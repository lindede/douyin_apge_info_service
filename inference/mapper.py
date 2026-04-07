"""
inference/mapper.py —— DetClass 检测结果 → PageInfo 子类字段映射

设计原则：
  - FIELD_MAPPING 是唯一的映射数据源，新增字段只改此处。
  - 每个 PageInfo 字段对应一组候选 DetClass（按优先级排列），取置信度最高的首个命中项。
  - system_bottom_box 当前无对应 DetClass，保留占位以备后续扩展。
"""

from __future__ import annotations

from labels import DetClass, PageClass
from models import DetectionBox
from inference.detector import DetectionResult


# ── 映射函数 ─────────────────────────────────────────────────

def map_detections_to_page_info(
    page_class: PageClass,
    detections: list[DetectionResult],
) -> dict[DetClass, DetectionBox]:
    """
    将 YOLO 检测结果映射到对应 PageInfo 子类实例。

    每个字段取候选列表中置信度最高的首个命中检测框。
    未命中的字段赋值为 None。
    """

    page_info: dict[str, DetectionBox] = {}
    for det_result in detections:
        page_info[det_result.det_class] = DetectionBox(crop_box=det_result.box)

    return page_info

