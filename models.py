"""核心数据模型。

统一定义页面分类、动作计划、OCR 页面信息和窗口几何信息，减少模块间的字符串耦合。
"""

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, Tuple


@dataclass
class DetectionBox:
    crop_box: tuple[int, int, int, int] | None = None
    normalized_text: str | None = None

    def best_text(self) -> str | None:
        """返回最优文字（目前只有 normalized_text 一个来源）"""
        return self.normalized_text

