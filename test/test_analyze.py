"""
test/test_analyze.py —— /v1/analyze 接口测试脚本

用法：
  # 服务已启动的情况下，在项目根目录执行：
  python test/test_analyze.py

  # 指定服务地址或图片目录：
  python test/test_analyze.py --host http://localhost:8000 --images test/images
"""

from __future__ import annotations

import argparse
import base64
import sys
import time
from pathlib import Path

# 将项目根目录加入 sys.path，使 test/ 子目录下也能直接 import 项目模块
sys.path.insert(0, str(Path(__file__).parent.parent))

import requests

# ── 合法值（与 labels.py 保持同步）────────────────────────────
VALID_PAGE_CLASSES = {
    "DouyinEarningTasksPageInfo",
    "DouyinOpenChestRewardsPageInfo",
    "DouyinTotalRewardsPageInfo",
    "DouyinNextAdPageInfo",
    "DouyinAdShowPageInfo",
    "DouyinHomePageInfo",
    "AndroidDesktopPageInfo",
    "OtherPageInfo",
}
VALID_MODEL_SOURCES = {"yolo", "llm"}
REQUIRED_RESPONSE_KEYS = {"page_class", "class_confidence", "page_info", "detections", "model_source"}


# ── 辅助函数 ─────────────────────────────────────────────────

def encode_image(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode()


def check_health(host: str) -> bool:
    try:
        r = requests.get(f"{host}/v1/health", timeout=5)
        r.raise_for_status()
        print(f"[health] ✅  {r.json()}\n")
        return True
    except Exception as e:
        print(f"[health] ❌  服务未响应：{e}")
        return False


def validate_response(data: dict) -> list[str]:
    """返回所有校验失败的错误信息列表，空列表表示全部通过。"""
    errors: list[str] = []

    # 必填字段
    missing = REQUIRED_RESPONSE_KEYS - data.keys()
    if missing:
        errors.append(f"缺少字段：{missing}")
        return errors  # 缺字段后续无法继续校验

    # page_class
    if data["page_class"] not in VALID_PAGE_CLASSES:
        errors.append(f"未知 page_class: {data['page_class']}")

    # class_confidence
    conf = data["class_confidence"]
    if not (0.0 <= conf <= 1.0):
        errors.append(f"class_confidence 超出范围：{conf}")

    # model_source
    if data["model_source"] not in VALID_MODEL_SOURCES:
        errors.append(f"未知 model_source: {data['model_source']}")

    # page_info
    if not isinstance(data["page_info"], dict):
        errors.append("page_info 不是 dict")

    # detections 结构
    for i, det in enumerate(data.get("detections", [])):
        for key in ("label", "label_index", "box", "confidence"):
            if key not in det:
                errors.append(f"detections[{i}] 缺少字段 {key}")
        if "box" in det and len(det["box"]) != 4:
            errors.append(f"detections[{i}].box 长度不为 4：{det['box']}")

    return errors


def analyze_image(host: str, image_path: Path) -> dict | None:
    try:
        payload = {"image_base64": encode_image(image_path), "run_det": True}
        t0 = time.perf_counter()
        r = requests.post(f"{host}/v1/analyze", json=payload, timeout=30)
        elapsed = (time.perf_counter() - t0) * 1000
        r.raise_for_status()
        return {"data": r.json(), "elapsed_ms": elapsed}
    except requests.HTTPError as e:
        print(f"    HTTP 错误 {e.response.status_code}: {e.response.text[:200]}")
    except Exception as e:
        print(f"    请求异常：{e}")
    return None


# ── 主流程 ───────────────────────────────────────────────────

def run_tests(host: str, images_dir: Path) -> None:
    images = sorted(images_dir.glob("*.png")) + sorted(images_dir.glob("*.jpg"))
    if not images:
        print(f"❌  {images_dir} 下未找到 PNG/JPG 图片")
        sys.exit(1)

    print(f"{'='*60}")
    print(f"  测试目标：{host}/v1/analyze")
    print(f"  图片目录：{images_dir}  共 {len(images)} 张")
    print(f"{'='*60}\n")

    if not check_health(host):
        sys.exit(1)

    passed = failed = 0

    for idx, img_path in enumerate(images, 1):
        print(f"[{idx:02d}/{len(images)}] {img_path.name}")
        result = analyze_image(host, img_path)

        if result is None:
            print("    ❌  请求失败\n")
            failed += 1
            continue

        data, elapsed_ms = result["data"], result["elapsed_ms"]
        errors = validate_response(data)

        # 打印关键结果
        page_class = data.get("page_class", "?")
        confidence = data.get("class_confidence", 0)
        source     = data.get("model_source", "?")
        det_count  = len(data.get("detections", []))
        pi_fields  = {k: "✓" if v else "·" for k, v in data.get("page_info", {}).items()}

        print(f"    page_class      : {page_class}")
        print(f"    confidence      : {confidence:.3f}   model_source: {source}")
        print(f"    detections      : {det_count} 个")
        print(f"    page_info fields: {pi_fields}")
        print(f"    耗时            : {elapsed_ms:.1f} ms")

        if errors:
            for e in errors:
                print(f"    ⚠️  {e}")
            print("    ❌  校验失败\n")
            failed += 1
        else:
            print("    ✅  校验通过\n")
            passed += 1

    # 汇总
    print(f"{'='*60}")
    print(f"  结果汇总：{passed} 通过 / {failed} 失败 / {len(images)} 总计")
    print(f"{'='*60}")
    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="测试 /v1/analyze 接口")
    parser.add_argument("--host",   default="http://localhost:8000", help="服务地址")
    parser.add_argument("--images", default="test/images",           help="图片目录")
    args = parser.parse_args()
    run_tests(args.host, Path(args.images))

