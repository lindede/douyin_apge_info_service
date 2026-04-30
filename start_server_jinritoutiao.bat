title jinritoutiao

SET CLS_MODEL_BASE=D:\ldd\AI\app\auto_click_ad_douyin_yolo_train_newcls_jinritoutiao\runs\cls\cls_v13\weights\best.pt
SET DET_MODEL_BASE=D:\ldd\AI\app\auto_click_ad_douyin_yolo_train_newcls_jinritoutiao\runs\det\det_v1\weights\best.pt
call conda activate yolo
uvicorn main:app --host 0.0.0.0 --port 8004 --workers 1