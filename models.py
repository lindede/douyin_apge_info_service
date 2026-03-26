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



#
# 页面信息的基础
#
@dataclass
class PageInfo:
    def iter_detection_boxes(self):
        for field_name, value in vars(self).items():
            if isinstance(value, DetectionBox):
                yield field_name, value

    def combined_text(self) -> str:
        return " ".join(
            detection_box.best_text()
            for _, detection_box in self.iter_detection_boxes()
            if detection_box.best_text()
        )


#
# 抖音APP-赚钱任务页面
#
@dataclass
class DouyinEarningTasksPageInfo(PageInfo):
    system_time: DetectionBox | None = None # 系统时间
    earning_task: DetectionBox | None = None # 赚钱任务

    #
    # 开宝箱得金币，
    # 用途：
    #   1.辅助判断是否在赚钱任务页面 
    #   2.这个检查框检测的文字是"看广告得金币"、"点击得XXX"、"xx分xx秒后领"，
    #       当是"看广告得金币"或"点击得XXX"时，说明这个任务可以点击去完成；
    #       当是"xx分xx秒后领"时，说明这个任务需要等待一段时间才能完成，暂时不处理这个任务
    #
    open_box_for_coins: DetectionBox | None = None 


#
# 抖音APP-获得开宝箱奖励页面
#
@dataclass
class DouyinOpenChestRewardsPageInfo(PageInfo):
    coins: DetectionBox | None = None # 金币，用途：1.辅助判断是否在开宝箱奖励页面
    
    #
    # 看广告再赚，
    # 用途：
    #   1.辅助判断是否在开宝箱奖励页面 
    #   2.这个检查框检测的文字是"看广告再赚xxxx金币"，通过正则提取出金币数值，判断是否值得点击继续看广告
    #
    watch_ad_to_earn: DetectionBox | None = None 
    happy_to_receive: DetectionBox | None = None # 开心收下


#
# 抖音APP-累计获得奖励页面
#
@dataclass
class DouyinTotalRewardsPageInfo(PageInfo):
    coins: DetectionBox | None = None # 金币

    #
    # 评价并收下金币，用途：1.辅助判断是否在再看一个视频页面 2.如果coins数少于设定数值时点击退出该页面
    #
    rate_adn_get_coins: DetectionBox | None = None 



#
# 抖音APP-再看一个视频额外获得页面
#
@dataclass
class DouyinNextAdPageInfo(PageInfo):
    coins: DetectionBox | None = None # 金币

    #    
    # 领取奖励，
    # 用途：
    #   1.辅助判断是否在再看一个视频页面 
    #   2.如果coins数大于等于设定数值时点击该按钮跳转到下一个广告页面
    #
    receive_reward: DetectionBox | None = None
    insist_exit: DetectionBox | None = None # 坚持退出，用途：1.辅助判断是否在再看一个视频页面 2.如果coins数少于设定数值时点击退出该页面


#
# 抖音APP-广告展示页面
#
@dataclass
class DouyinAdShowPageInfo(PageInfo):
    title: DetectionBox | None = None # 广告提示，用途：1.辅助判断是否在广告页面
    get_reward: DetectionBox | None = None # 领取奖励，用途：1.辅助判断是否在广告页面 2.如果识别的文字是"领取奖励"，说明广告已经结束，可以点击领取奖励  


#
# 抖音APP-首页页面
#
@dataclass
class DouyinHomePageInfo(PageInfo):
    home: DetectionBox | None = None # 首页，用途：1.辅助判断是否在首页
    me: DetectionBox | None = None # 我的，用途：1.辅助判断是否在首页


#
# Android系统-桌面页面
#
@dataclass
class AndroidDesktopPageInfo(PageInfo):
    system_time: DetectionBox | None = None # 系统时间，用途：1.辅助判断是否在桌面
    douyin_box: DetectionBox | None = None # 抖音急速版位置框，用途：1.辅助判断是否在桌面 2.如果在桌面，尝试点击该位置启动抖音
    system_bottom_box: DetectionBox | None = None # 系统底部导航栏位置框， 用途：辅助判断是否在桌面


#
# 其他页面（无法识别的页面）
#
@dataclass
class OtherPageInfo(PageInfo):
    pass  # 未知页面，无特定检测目标


#
# 其他页面
#
@dataclass
class OtherPageInfo(PageInfo):
    pass;
