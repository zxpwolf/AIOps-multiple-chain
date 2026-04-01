#!/bin/bash
# 故障注入脚本

SERVICE_URL="${1:-http://localhost:8002}"
FAULT_TYPE="${2:-cpu}"
DURATION="${3:-60}"
INTENSITY="${4:-80}"

echo "============================================================"
echo "🔧 故障注入"
echo "============================================================"
echo "目标服务：$SERVICE_URL"
echo "故障类型：$FAULT_TYPE"
echo "持续时间：${DURATION}s"
echo "强度：$INTENSITY"
echo "============================================================"
echo ""

# 注入故障
response=$(curl -s -X POST "$SERVICE_URL/api/inject_fault" \
  -H "Content-Type: application/json" \
  -d "{\"type\":\"$FAULT_TYPE\",\"duration\":$DURATION,\"intensity\":$INTENSITY}")

echo "响应：$response"
echo ""

# 检查故障状态
echo "故障状态:"
curl -s "$SERVICE_URL/api/fault_status" | python3 -m json.tool 2>/dev/null || curl -s "$SERVICE_URL/api/fault_status"
echo ""

echo "============================================================"
echo "💡 提示"
echo "============================================================"
echo "查看 Grafana 仪表板：http://localhost:3000"
echo "查看 Prometheus 指标：http://localhost:9090"
echo ""
echo "清除故障:"
echo "  curl -X DELETE $SERVICE_URL/api/inject_fault"
echo "============================================================"
