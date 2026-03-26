# 抖音页面信息检测服务

基于 YOLO 模型（+ 大模型兜底）的抖音 APP 截图分析服务，输出页面分类和关键元素检测结果。

---

## 设计说明

本节记录服务设计阶段的核心决策及其依据。

### 现有资产

| 文件 | 作用 |
|------|------|
| `cls_v15_best.pt` | YOLO 分类模型（yolo11n-cls），识别 8 种页面类型 |
| `det_v18_best.pt` | YOLO 检测模型（yolo11n），识别 18 种页面元素 |
| `labels.py` | 唯一标签源，`PageClass`（8 类）+ `DetClass`（18 类） |
| `models.py` | 输出数据结构，每种页面对应一个 `PageInfo` 子类 |
| `settings.py` | 模型路径、图片尺寸、置信度阈值 |

### 推理流水线

```
输入图片
    │
    ▼
┌─────────────────────┐
│  CLS Model          │  → PageClass + confidence
│  (yolo11n-cls)      │
└─────────────────────┘
    │
    ├─ confidence < CLS_CONF_THRESH ──→ 大模型 API（返回分类 + 文字）
    │
    ▼  confidence >= CLS_CONF_THRESH
┌─────────────────────┐
│  DET Model          │  → List[BBox + DetClass + conf]
│  (yolo11n)          │
└─────────────────────┘
    │
    ▼
┌─────────────────────┐
│  mapper             │  DetClass boxes → PageInfo 子类字段
└─────────────────────┘
    │
    ▼
AnalyzeResponse（page_class + class_confidence + page_info + detections + model_source）
```

### 关键设计决策

#### 1. 大模型使用场景

**决策：仅当 CLS 置信度低于 `CLS_CONF_THRESH`（默认 0.6）时，回退大模型 API。**

- YOLO 置信度高时无需调用大模型，延迟低、成本低。
- 大模型作为兜底，处理截图模糊、页面变化等边界情况。
- 大模型与 YOLO 路径返回相同的 `AnalyzeResponse` 结构，调用方无感知差异，通过 `model_source` 字段区分来源。

#### 2. `normalized_text` 的来源

**决策：YOLO 路径只输出 bbox 坐标，`normalized_text` 为 null；大模型路径由模型同时返回文字内容。**

- YOLO 模型本身不做 OCR，bbox 坐标已足够上游业务（点击、判断）使用。
- 引入独立 OCR 模块会增加复杂度和延迟，暂不引入。
- 低置信度场景回退大模型时，文字识别由大模型一并完成，无额外成本。

#### 3. 图片输入格式

**决策：实现 base64 JSON body；接口同时声明 multipart/form-data 端点。**

- base64 方便调用方（Python 脚本、其他服务）直接集成，无需处理 multipart 编码。
- multipart 端点（`/v1/analyze/upload`）同步声明，便于后续扩展或通过 Web 页面直接上传。

#### 4. 全部页面类型均需处理

**决策：8 种 `PageClass` 全部有对应 `PageInfo` 子类，包括 `OtherPageInfo` 和 `AndroidDesktopPageInfo`。**

- `OtherPageInfo`：在设计阶段补充定义（`models.py` 原始版本缺失），无检测字段，作为未知页面的占位。
- `AndroidDesktopPageInfo`：需检测系统时间、抖音图标位置，用于自动化流程中判断是否需要重新启动抖音。
- `mapper.py` 中 `FIELD_MAPPING` 覆盖全部 8 种页面，是扩展字段的唯一入口。

#### 5. 并发模型

**决策：使用 FastAPI 同步路由 + 单 worker，不引入任务队列。**

- 场景：多设备并发调用，但并发量在 FastAPI 线程池可承受范围内。
- YOLO 模型权重只读、无可变状态，多线程并发读安全。
- 单 worker（`--workers 1`）避免多进程重复加载模型占用显存/内存。
- 后续扩容方案：Nginx 反向代理 + 多实例，每实例独立加载模型。

---

## 功能概述

| 能力 | 说明 |
|------|------|
| 页面分类 | 识别 8 种页面类型（赚钱任务、开宝箱、广告、首页等） |
| 元素检测 | 检测 18 种页面元素（按钮、金币、时间等）的位置 |
| 大模型兜底 | 分类置信度不足时自动回退大模型 API，同时返回元素文字 |

---

## 目录结构

```
douyin_page_info_service/
├── main.py               # FastAPI 入口
├── settings.py           # 全局配置（阈值、模型路径、LLM 参数）
├── labels.py             # 标签定义（PageClass / DetClass）
├── models.py             # 数据模型（PageInfo 子类）
├── requirements.txt
│
├── api/
│   ├── schemas.py        # Pydantic 请求/响应模型
│   └── routes.py         # 路由定义
│
├── inference/
│   ├── classifier.py     # CLS 模型封装
│   ├── detector.py       # DET 模型封装
│   ├── mapper.py         # DetClass → PageInfo 字段映射
│   └── pipeline.py       # 推理编排 + 全局单例
│
└── llm/
    └── client.py         # 大模型 API 客户端
```

---

## 安装与启动

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量（大模型回退，可选）

```bash
# Windows PowerShell
$env:LLM_API_KEY  = "sk-..."
$env:LLM_BASE_URL = "https://api.openai.com/v1"   # 或其他兼容端点
$env:LLM_MODEL    = "gpt-4o"                       # 默认值

# Linux / macOS
export LLM_API_KEY="sk-..."
export LLM_BASE_URL="https://api.openai.com/v1"
export LLM_MODEL="gpt-4o"
```

> 若不配置大模型，低置信度截图将返回 `OtherPageInfo`。

### 3. 启动服务

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 1
```

> `--workers 1`：YOLO 模型非线程安全，单进程内并发由 FastAPI 线程池管理。  
> 多实例扩容请在负载均衡层（Nginx）部署多个进程。

启动后访问交互文档：`http://localhost:8000/docs`

---

## API 接口

### `POST /v1/analyze` — 页面分析（base64）

**请求体：**
```json
{
  "image_base64": "<base64 编码的 JPG/PNG>",
  "run_det": true
}
```

**响应体：**
```json
{
  "page_class": "DouyinEarningTasksPageInfo",
  "class_confidence": 0.92,
  "page_info": {
    "system_time":        { "crop_box": [0, 12, 80, 30], "normalized_text": null },
    "earning_task":       { "crop_box": [10, 200, 245, 240], "normalized_text": null },
    "open_box_for_coins": null
  },
  "detections": [
    { "label": "earning_task_ready_button", "label_index": 1, "box": [10, 200, 245, 240], "confidence": 0.87 }
  ],
  "model_source": "yolo"
}
```

| 字段 | 说明 |
|------|------|
| `page_class` | 页面类型名称（见 `labels.PageClass`） |
| `class_confidence` | 分类置信度（0~1） |
| `page_info` | 页面元素信息（字段与对应 `PageInfo` 子类一致） |
| `detections` | 全部 YOLO 检测框（LLM 路径时为空列表） |
| `model_source` | `"yolo"` 或 `"llm"` |

### `POST /v1/analyze/upload` — 页面分析（文件上传）

`multipart/form-data`，字段名 `file`，可选参数 `run_det=true`。

### `GET /v1/health` — 健康检查

```json
{ "status": "ok", "version": "1.0.0" }
```

### `GET /v1/classes` — 页面分类定义

### `GET /v1/labels` — 检测标签定义

---

## 核心配置（settings.py）

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `CLS_CONF_THRESH` | `0.6` | 低于此值回退大模型 |
| `DET_CONF_THRESH` | `0.5` | 目标检测过滤阈值 |
| `IMG_WIDTH/HEIGHT` | `255 × 567` | 训练时截图分辨率 |
| `LLM_MODEL` | `gpt-4o` | 可通过环境变量覆盖 |

