# AIOps 根因分析快速指南

## 🚀 5 分钟快速开始

### 1. 启动系统

```bash
cd /app/working/AIOps-multiple-chain
docker-compose up -d
```

### 2. 验证服务

```bash
# 检查所有服务状态
docker-compose ps

# 测试入口服务
curl http://localhost:8001/health
```

### 3. 访问监控

- **Grafana:** http://localhost:3000 (admin/admin)
- **Prometheus:** http://localhost:9090

### 4. 模拟流量

```bash
# 发送 100 个请求
./scripts/simulate_traffic.sh 100
```

### 5. 注入故障

```bash
# 在 B-2 服务注入 CPU 故障
./scripts/inject_fault.sh http://localhost:8003 cpu 60 80
```

### 6. 观察根因

1. 打开 Grafana 仪表板
2. 查看 CPU 使用率图表
3. 发现 B-2 服务 CPU 飙升
4. 确认根因位置

---

## 📊 典型场景

### 场景 1: B 层 CPU 故障

```bash
# 注入故障
./scripts/inject_fault.sh http://localhost:8003 cpu 120 90

# 观察指标
# - B-2 CPU 使用率飙升到 90%
# - A 服务延迟增加
# - C、D 服务正常
```

### 场景 2: C 层延迟故障

```bash
# 注入延迟故障
./scripts/inject_fault.sh http://localhost:8005 latency 120 500

# 观察指标
# - C 服务延迟增加 500ms
# - B 层等待时间增加
# - A 服务整体延迟增加
```

### 场景 3: D 层错误故障

```bash
# 注入错误故障
./scripts/inject_fault.sh http://localhost:8006 error 60 50

# 观察指标
# - D 服务错误率 50%
# - 全链路错误率上升
# - 错误追踪定位到 D 层
```

---

## 🔍 根因分析步骤

### 步骤 1: 查看告警

访问 Prometheus Alerts: http://localhost:9090/alerts

### 步骤 2: 分析指标

在 Grafana 中查看:
- CPU 使用率 - 哪个服务异常？
- 请求延迟 - 哪层延迟最高？
- 错误率 - 错误从哪开始？

### 步骤 3: 追踪链路

```bash
# 查看完整链路追踪
curl http://localhost:8001/api/trace

# 返回：{"trace_id": "xxx", "path": ["a-1", "b-2", "c-1", "d-1"]}
```

### 步骤 4: 定位根因

根据指标判断:
- 如果 B 层 CPU 高，其他正常 → 根因在 B
- 如果 C 层延迟高，B 层等待 → 根因在 C
- 如果 D 层错误高，全链路错误 → 根因在 D

---

## 🛠️ 常用命令

```bash
# 查看服务日志
docker-compose logs service-a
docker-compose logs service-b-2

# 查看指标
curl http://localhost:8001/metrics

# 清除故障
curl -X DELETE http://localhost:8003/api/inject_fault

# 重启服务
docker-compose restart service-b-2

# 停止所有
docker-compose down
```

---

## 📈 监控指标说明

| 指标 | 类型 | 说明 |
|-----|------|------|
| `cpu_usage_percent` | Gauge | CPU 使用率 (%) |
| `memory_usage_bytes` | Gauge | 内存使用 (字节) |
| `request_total` | Counter | 请求总数 |
| `request_duration_seconds` | Histogram | 请求延迟分布 |
| `error_total` | Counter | 错误总数 |
| `fault_injected` | Gauge | 故障注入状态 |

---

## 🎯 学习路径

1. **入门**: 启动系统，观察正常状态指标
2. **实践**: 注入单个故障，观察指标变化
3. **进阶**: 同时注入多个故障，练习根因定位
4. **深入**: 修改告警阈值，自定义仪表板

---

**更多文档:** 查看 [README.md](README.md) 获取完整说明
