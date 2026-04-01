#!/usr/bin/env python3
"""
Service A - 入口服务
负责接收外部请求，并分发到 B 层服务
"""

import os
import random
import time
import asyncio
import aiohttp
from datetime import datetime
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
import psutil

# 配置
SERVICE_NAME = os.getenv("SERVICE_NAME", "a")
SERVICE_PORT = int(os.getenv("SERVICE_PORT", "8001"))
INSTANCE_ID = os.getenv("INSTANCE_ID", "a-1")
REGION = os.getenv("REGION", "cn-shanghai")

# B 层服务列表
B_SERVICES = [
    os.getenv("SERVICE_B_1", "http://service-b-1:8002"),
    os.getenv("SERVICE_B_2", "http://service-b-2:8003"),
    os.getenv("SERVICE_B_3", "http://service-b-3:8004"),
]

app = FastAPI(title=f"Service-{SERVICE_NAME.upper()}", version="1.0.0")

# 指标定义
REQUEST_TOTAL = Counter(
    'request_total',
    'Total requests',
    ['service', 'instance', 'method', 'status']
)

REQUEST_DURATION = Histogram(
    'request_duration_seconds',
    'Request duration in seconds',
    ['service', 'instance'],
    buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0]
)

CPU_USAGE = Gauge(
    'cpu_usage_percent',
    'CPU usage percentage',
    ['service', 'instance']
)

MEMORY_USAGE = Gauge(
    'memory_usage_bytes',
    'Memory usage in bytes',
    ['service', 'instance']
)

FAULT_INJECTED = Gauge(
    'fault_injected',
    'Fault injection status',
    ['service', 'instance', 'fault_type']
)

UPSTREAM_CALLS = Counter(
    'upstream_calls_total',
    'Total upstream calls',
    ['service', 'instance', 'target']
)

ERROR_TOTAL = Counter(
    'error_total',
    'Total errors',
    ['service', 'instance', 'error_type']
)

# 故障状态
fault_state = {
    "active": False,
    "type": None,
    "intensity": 0,
    "start_time": None,
    "duration": 0
}


def get_cpu_usage():
    """获取 CPU 使用率"""
    return psutil.cpu_percent(interval=0.1)


def get_memory_usage():
    """获取内存使用"""
    return psutil.virtual_memory().used


async def inject_cpu_load(intensity: int, duration: float):
    """注入 CPU 负载"""
    start = time.time()
    while time.time() - start < duration:
        _ = sum(i * i for i in range(10000))
        await asyncio.sleep(0.001)


@app.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "service": SERVICE_NAME,
        "instance": INSTANCE_ID,
        "timestamp": datetime.now().isoformat()
    }


@app.get("/metrics")
async def metrics():
    """Prometheus 指标"""
    CPU_USAGE.labels(service=SERVICE_NAME, instance=INSTANCE_ID).set(get_cpu_usage())
    MEMORY_USAGE.labels(service=SERVICE_NAME, instance=INSTANCE_ID).set(get_memory_usage())
    
    if fault_state["active"]:
        FAULT_INJECTED.labels(
            service=SERVICE_NAME,
            instance=INSTANCE_ID,
            fault_type=fault_state["type"]
        ).set(1)
    else:
        FAULT_INJECTED.labels(
            service=SERVICE_NAME,
            instance=INSTANCE_ID,
            fault_type="none"
        ).set(0)
    
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/api/inject_fault")
async def inject_fault(fault: dict):
    """注入故障"""
    global fault_state
    
    fault_type = fault.get("type", "cpu")
    duration = fault.get("duration", 60)
    intensity = fault.get("intensity", 50)
    
    fault_state = {
        "active": True,
        "type": fault_type,
        "intensity": intensity,
        "start_time": time.time(),
        "duration": duration
    }
    
    if fault_type == "cpu":
        asyncio.create_task(inject_cpu_load(intensity, duration))
    
    return {
        "status": "fault_injected",
        "type": fault_type,
        "duration": duration,
        "intensity": intensity
    }


@app.get("/api/fault_status")
async def fault_status():
    """获取故障状态"""
    global fault_state
    
    if fault_state["active"]:
        elapsed = time.time() - fault_state["start_time"]
        if elapsed >= fault_state["duration"]:
            fault_state["active"] = False
    
    return fault_state


@app.delete("/api/inject_fault")
async def clear_fault():
    """清除故障"""
    global fault_state
    fault_state = {
        "active": False,
        "type": None,
        "intensity": 0,
        "start_time": None,
        "duration": 0
    }
    return {"status": "fault_cleared"}


@app.get("/api/request")
async def handle_request():
    """处理请求 - 转发到 B 层服务"""
    start_time = time.time()
    method = "GET"
    
    try:
        extra_latency = 0
        if fault_state["active"] and fault_state["type"] == "latency":
            extra_latency = fault_state["intensity"] / 1000.0
            await asyncio.sleep(extra_latency)
        
        if fault_state["active"] and fault_state["type"] == "error":
            if random.random() < fault_state["intensity"] / 100:
                ERROR_TOTAL.labels(service=SERVICE_NAME, instance=INSTANCE_ID, error_type="injected").inc()
                raise HTTPException(status_code=500, detail="Injected error")
        
        target_service = random.choice(B_SERVICES)
        target_name = target_service.split("//")[1].split(":")[0]
        
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{target_service}/api/request", timeout=aiohttp.ClientTimeout(total=5)) as resp:
                result = await resp.json()
        
        REQUEST_TOTAL.labels(service=SERVICE_NAME, instance=INSTANCE_ID, method=method, status="200").inc()
        UPSTREAM_CALLS.labels(service=SERVICE_NAME, instance=INSTANCE_ID, target=target_name).inc()
        
        duration = time.time() - start_time
        REQUEST_DURATION.labels(service=SERVICE_NAME, instance=INSTANCE_ID).observe(duration)
        
        return {
            "service": SERVICE_NAME,
            "instance": INSTANCE_ID,
            "duration": duration,
            "downstream": result,
            "trace_id": result.get("trace_id", "")
        }
    
    except HTTPException:
        raise
    except Exception as e:
        REQUEST_TOTAL.labels(service=SERVICE_NAME, instance=INSTANCE_ID, method=method, status="500").inc()
        ERROR_TOTAL.labels(service=SERVICE_NAME, instance=INSTANCE_ID, error_type=str(type(e).__name__)).inc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/trace")
async def trace_request():
    """追踪请求链路"""
    start_time = time.time()
    trace_id = f"trace-{int(time.time() * 1000)}-{random.randint(1000, 9999)}"
    path = [INSTANCE_ID]
    
    try:
        target_service = random.choice(B_SERVICES)
        target_name = target_service.split("//")[1].split(":")[0]
        
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{target_service}/api/trace", timeout=aiohttp.ClientTimeout(total=5)) as resp:
                result = await resp.json()
        
        path.extend(result.get("path", []))
        
        return {"trace_id": trace_id, "path": path, "duration": time.time() - start_time}
    
    except Exception as e:
        return {"trace_id": trace_id, "path": path, "error": str(e)}


@app.get("/")
async def root():
    """根路径"""
    return {
        "service": f"Service-{SERVICE_NAME.upper()}",
        "instance": INSTANCE_ID,
        "version": "1.0.0",
        "status": "running"
    }


if __name__ == "__main__":
    import uvicorn
    print(f"🚀 Starting Service-{SERVICE_NAME.upper()} ({INSTANCE_ID}) on port {SERVICE_PORT}")
    uvicorn.run(app, host="0.0.0.0", port=SERVICE_PORT)
