title routing

SET DOUYIN_LITE_BASE_URL=http://localhost:8001
SET KUAISHOU_LITE_BASE_URL=http://localhost:8002
SET HONGGUO_BASE_URL=http://localhost:8003
SET JINRITOUTIAO_LITE_BASE_URL=http://localhost:8004
SET WUKONG_BASE_URL=http://localhost:8005
SET BAIDU_LITE_BASE_URL=http://localhost:8006
call conda activate yolo
uvicorn routing_proxy_main:app --host 0.0.0.0 --port 8000 --workers 1