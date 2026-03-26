"""
inference/mapper.py —— DetClass 检测结果 → PageInfo 子类字段映射

设计原则：
  - FIELD_MAPPING 是唯一的映射数据源，新增字段只改此处。
  - 每个 PageInfo 字段对应一组候选 DetClass（按优先级排列），取置信度最高的首个命中项。
  - system_bottom_box 当前无对应 DetClass，保留占位以备后续扩展。
"""

from __future__ import annotations

from labels import DetClass, PageClass
from models import (
    AndroidDesktopPageInfo,
    DetectionBox,
    DouyinAdShowPageInfo,
    DouyinEarningTasksPageInfo,
    DouyinHomePageInfo,
    DouyinNextAdPageInfo,
    DouyinOpenChestRewardsPageInfo,
    DouyinTotalRewardsPageInfo,
    OtherPageInfo,
    PageInfo,
)
from inference.detector import DetectionResult


# ── 字段候选映射表 ───────────────────────────────────────────
# 格式：{ PageClass → { field_name → [DetClass候选列表（优先级从高到低）] } }
# 候选列表为空表示该字段当前无 YOLO 对应标签，始终为 None。

FIELD_MAPPING: dict[PageClass, dict[str, list[DetClass]]] = {

    PageClass.DouyinEarningTasksPageInfo: {
        "system_time":        [DetClass.system_time],
        "earning_task":       [DetClass.earning_task_ready_button,
                               DetClass.earning_task_waiting_button],
        "open_box_for_coins": [DetClass.open_box_for_coins_button,
                               DetClass.open_box_for_coins_waiting_button],
    },

    PageClass.DouyinOpenChestRewardsPageInfo: {
        "coins":            [DetClass.coins],
        "watch_ad_to_earn": [DetClass.watch_ad_to_earn_button],
        "happy_to_receive": [DetClass.happy_to_receive_button],
    },

    PageClass.DouyinTotalRewardsPageInfo: {
        "coins":             [DetClass.coins],
        "rate_adn_get_coins": [DetClass.rate_and_get_coins_button],
    },

    PageClass.DouyinNextAdPageInfo: {
        "coins":          [DetClass.coins],
        "receive_reward": [DetClass.get_reward_ready_button,
                           DetClass.get_reward_waiting_button],
        "insist_exit":    [DetClass.insist_exit_button],
    },

    PageClass.DouyinAdShowPageInfo: {
        "title":      [DetClass.ad_title],
        "get_reward": [DetClass.get_reward_ready_button,
                       DetClass.get_reward_waiting_button,
                       DetClass.receive_reward_to_next_adA_button],
    },

    PageClass.DouyinHomePageInfo: {
        "home": [DetClass.douyin_home_button],
        "me":   [DetClass.douyin_me_button],
    },

    PageClass.AndroidDesktopPageInfo: {
        "system_time":      [DetClass.system_time],
        "douyin_box":       [DetClass.douyin_lite_lanch_icon],
        "system_bottom_box": [],   # 暂无对应 DetClass
    },

    PageClass.OtherPageInfo: {},   # 无字段
}


# ── PageClass → PageInfo 子类 ────────────────────────────────

PAGE_INFO_CLASS_MAP: dict[PageClass, type[PageInfo]] = {
    PageClass.DouyinEarningTasksPageInfo:     DouyinEarningTasksPageInfo,
    PageClass.DouyinOpenChestRewardsPageInfo: DouyinOpenChestRewardsPageInfo,
    PageClass.DouyinTotalRewardsPageInfo:     DouyinTotalRewardsPageInfo,
    PageClass.DouyinNextAdPageInfo:           DouyinNextAdPageInfo,
    PageClass.DouyinAdShowPageInfo:           DouyinAdShowPageInfo,
    PageClass.DouyinHomePageInfo:             DouyinHomePageInfo,
    PageClass.AndroidDesktopPageInfo:         AndroidDesktopPageInfo,
    PageClass.OtherPageInfo:                  OtherPageInfo,
}


# ── 映射函数 ─────────────────────────────────────────────────

def map_detections_to_page_info(
    page_class: PageClass,
    detections: list[DetectionResult],
) -> PageInfo:
    """
    将 YOLO 检测结果映射到对应 PageInfo 子类实例。

    每个字段取候选列表中置信度最高的首个命中检测框。
    未命中的字段赋值为 None。
    """
    field_map   = FIELD_MAPPING.get(page_class, {})
    info_class  = PAGE_INFO_CLASS_MAP[page_class]

    # 构建 DetClass → 最高置信度检测结果 的查找表（detections 已按置信度降序）
    det_lookup: dict[DetClass, DetectionResult] = {}
    for det in detections:
        if det.det_class not in det_lookup:
            det_lookup[det.det_class] = det

    kwargs: dict[str, DetectionBox | None] = {}
    for field_name, candidates in field_map.items():
        matched = next(
            (det_lookup[c] for c in candidates if c in det_lookup),
            None,
        )
        kwargs[field_name] = (
            DetectionBox(crop_box=matched.box) if matched else None
        )

    return info_class(**kwargs)

