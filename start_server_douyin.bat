title douyin

SET CLS_MODEL_BASE=D:\ldd\AI\app\auto_click_ad_douyin_yolo_train_newcls_douyin\runs\cls\cls_v12\weights\best.pt
SET DET_MODEL_BASE=D:\ldd\AI\app\auto_click_ad_douyin_yolo_train_newcls_douyin\runs\det\det_v12\weights\best.pt
call conda activate yolo
uvicorn main:app --host 0.0.0.0 --port 8001 --workers 1