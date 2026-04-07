title douyin

SET CLS_MODEL_BASE=D:\ldd\AI\app\douyin_apge_info_service\cls_v13_douyin_best.pt
SET DET_MODEL_BASE=D:\ldd\AI\app\douyin_apge_info_service\det_v13_douyin_best.pt
call conda activate yolo
uvicorn main:app --host 0.0.0.0 --port 8001 --workers 1