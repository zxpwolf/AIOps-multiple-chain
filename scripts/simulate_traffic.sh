#!/bin/bash
# 流量模拟脚本 - 持续发送请求到服务 A

SERVICE_A_URL="${SERVICE_A_URL:-http://localhost:8001}"
REQUEST_COUNT="${1:-100}"
INTERVAL="${2:-0.1}"

echo "============================================================"
echo "🚀 AIOps 多链路流量模拟"
echo "============================================================"
echo "目标服务：$SERVICE_A_URL"
echo "请求次数：$REQUEST_COUNT"
echo "请求间隔：${INTERVAL}s"
echo "============================================================"
echo ""

success=0
failed=0

for i in $(seq 1 $REQUEST_COUNT); do
    response=$(curl -s -w "\n%{http_code}" "$SERVICE_A_URL/api/request" 2>/dev/null)
    http_code=$(echo "$response" | tail -n1)
    
    if [ "$http_code" = "200" ]; then
        ((success++))
        echo "[$i] ✅ Request successful (${http_code})"
    else
        ((failed++))
        echo "[$i] ❌ Request failed (${http_code})"
    fi
    
    sleep $INTERVAL
done

echo ""
echo "============================================================"
echo "📊 统计结果"
echo "============================================================"
echo "总请求数：$REQUEST_COUNT"
echo "成功：$success"
echo "失败：$failed"
echo "成功率：$(echo "scale=2; $success * 100 / $REQUEST_COUNT" | bc)%"
echo "============================================================"
