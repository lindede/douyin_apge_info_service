from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import Response
import httpx
import json
import os
from pathlib import Path

app = FastAPI()

# 路由表：参数值 -> 后端地址
SERVICE_MAP = {
    "douyin_lite":       os.getenv("DOUYIN_LITE_BASE_URL",       "http://localhost:8001"),     # port1
    "kuaishou_lite":     os.getenv("KUAISHOU_LITE_BASE_URL",     "http://localhost:8002"),      # port2  
    "hongguo":           os.getenv("HONGGUO_BASE_URL",           "http://localhost:8003"),      # port3
    "jinritoutiao_lite": os.getenv("JINRITOUTIAO_LITE_BASE_URL", "http://localhost:8004"),     # port4
    "wukong":            os.getenv("WUKONG_BASE_URL",            "http://localhost:8005"),     # port5
    "baidu_lite":        os.getenv("BAIDU_LITE_BASE_URL",        "http://localhost:8006"),     # port6
}

@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def proxy(request: Request, path: str):
    # 读取 body 解析参数（假设是 JSON）
    body = await request.body()
    
    try:
        data = json.loads(body) if body else {}
    except:
        data = {}
    
    # 根据参数选择服务（假设参数名叫 service_type）
    service_key = data.get("video_app")
    
    print(f"service_key: {service_key}")
    #print(data)
    if not service_key or service_key not in SERVICE_MAP:
        raise HTTPException(status_code=400, detail=f"Unknown service: {service_key}")
    
    target_base = SERVICE_MAP[service_key]
    target_url = f"{target_base}/{path}"
    
    # 转发请求
    async with httpx.AsyncClient() as client:
        try:
            response = await client.request(
                method=request.method,
                url=target_url,
                content=body,
                headers={k: v for k, v in request.headers.items() if k.lower() != "host"},
                params=request.query_params,
                timeout=30.0,
            )
            # request() 默认已读完 body；不能再 aiter_raw()，否则会 httpx.StreamConsumed
            skip = {"transfer-encoding", "connection", "content-encoding"}
            out_headers = {
                k: v
                for k, v in response.headers.items()
                if k.lower() not in skip
            }
            return Response(
                content=response.content,
                status_code=response.status_code,
                headers=out_headers,
            )
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"Backend error: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)