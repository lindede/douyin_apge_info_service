"""
test/test_debut_pipeline_analyze.py —— InferencePipeline.analyze 接口测试调试脚本
"""

import sys
from pathlib import Path

# 将项目根目录加入 sys.path，使 test/ 子目录下也能直接 import 项目模块
sys.path.insert(0, str(Path(__file__).parent.parent))

from inference.pipeline import get_pipeline


def debug_pipeline_analyze():
    
    pipeline = get_pipeline()

    # 读取测试图片（请替换为实际路径）
    with open("test/images/capture_test_20260324_153211.png", "rb") as f:
        image_bytes = f.read()

    # 调用 analyze 方法
    response = pipeline.analyze(image_bytes)

    # 打印结果
    print("分析结果：")
    print(response)


if __name__ == "__main__":
    debug_pipeline_analyze()


