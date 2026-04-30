title kuaishou

SET CLS_MODEL_BASE=D:\ldd\AI\app\auto_click_ad_douyin_yolo_train_newcls_kuaishou\runs\cls\cls_v19\weights\best.pt
SET DET_MODEL_BASE=D:\ldd\AI\app\auto_click_ad_douyin_yolo_train_newcls_kuaishou\runs\det\det_v14\weights\best.pt
call conda activate yolo
uvicorn main:app --host 0.0.0.0 --port 8002 --workers 1