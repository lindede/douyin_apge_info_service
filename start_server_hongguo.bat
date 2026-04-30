title hongguo

SET CLS_MODEL_BASE=D:\ldd\AI\app\auto_click_ad_douyin_yolo_train_newcls_honguo\runs\cls\cls_v12\weights\best.pt
SET DET_MODEL_BASE=D:\ldd\AI\app\auto_click_ad_douyin_yolo_train_newcls_honguo\runs\det\det_v13\weights\best.pt
call conda activate yolo
uvicorn main:app --host 0.0.0.0 --port 8003 --workers 1