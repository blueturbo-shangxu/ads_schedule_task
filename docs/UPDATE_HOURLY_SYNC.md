# 成效数据同步任务调整说明

## 📋 变更原因

TikTok API 限制：**Time range cannot exceed 12 hours**

原计划每天同步前一天24小时的数据，但这超过了12小时的限制，因此需要调整同步策略。

---

## 🔄 变更内容

### 调整前（旧方案）
- **任务名称**: `daily_sync_performance_data`
- **调度时间**: 每天 03:00
- **同步范围**: 昨天 00:00:00 到今天 00:00:00（24小时）
- **问题**: 超过 API 12小时限制 ❌

### 调整后（新方案）
- **任务名称**: `hourly_sync_performance_data`
- **调度时间**: 每2小时一次（00:00, 02:00, 04:00...）
- **同步范围**: 3小时前的1小时数据
- **优点**:
  - ✅ 符合 API 限制（每次只同步1小时）
  - ✅ 更及时的数据更新
  - ✅ 3小时延迟确保数据稳定性

---

## 📊 同步示例

| 执行时间 | 同步数据时间范围 | 说明 |
|---------|-----------------|------|
| 00:00 | 21:00-22:00（前一天） | 同步前一天晚上9点的数据 |
| 02:00 | 23:00-00:00（前一天） | 同步前一天晚上11点的数据 |
| 04:00 | 01:00-02:00（当天） | 同步当天凌晨1点的数据 |
| 06:00 | 03:00-04:00（当天） | 同步当天凌晨3点的数据 |
| ... | ... | ... |
| 14:00 | 11:00-12:00（当天） | 同步当天上午11点的数据 |

**关键点**:
- 每次只同步1小时的数据
- 延迟3小时确保数据完整（TikTok 数据处理需要时间）
- 一天执行12次，覆盖完整的24小时

---

## 📂 修改的文件

1. **[src/tasks/celery_app.py](../src/tasks/celery_app.py)**
   - 修改调度配置：`crontab(minute=0, hour='*/2')`
   - 任务名改为 `hourly-sync-performance-data`

2. **[src/tasks/sync_tasks.py](../src/tasks/sync_tasks.py)**
   - 函数名改为 `hourly_sync_performance_data`
   - 修改时间计算逻辑：3小时前的1小时数据
   - 添加向后兼容别名 `daily_sync_performance_data`

3. **[test_scheduled_tasks.py](../test_scheduled_tasks.py)**
   - 测试函数改为 `test_sync_performance_hourly`
   - 命令行参数改为 `--task sync-performance-hourly`

4. **[src/api/test_tasks.py](../src/api/test_tasks.py)**
   - API 端点改为 `/test/task/sync-performance-hourly`
   - 更新说明文档

5. **[docs/TESTING_TASKS.md](../docs/TESTING_TASKS.md)**
   - 更新任务说明和调度时间表

---

## 🚀 使用方法

### 命令行测试

```bash
# 测试新的小时级同步任务
python test_scheduled_tasks.py --task sync-performance-hourly
```

### API 测试

```bash
# 使用 cURL
curl -X POST http://localhost:8000/test/task/sync-performance-hourly

# 或访问 Swagger 文档
# http://localhost:8000/docs
```

### 查看调度配置

```python
# 在 src/tasks/celery_app.py 中
'hourly-sync-performance-data': {
    'task': 'tasks.hourly_sync_performance_data',
    'schedule': crontab(minute=0, hour='*/2'),  # 每2小时
}
```

---

## 🔍 验证步骤

### 1. 检查任务是否正常调度

```bash
# 启动 Celery Worker with Beat
celery -A celery_worker worker --beat --loglevel=info

# 查看调度日志，应该看到：
# [INFO/Beat] Scheduler: Sending due task hourly-sync-performance-data
```

### 2. 手动测试任务

```bash
# 测试任务
python test_scheduled_tasks.py --task sync-performance-hourly

# 查看输出，确认时间范围正确
# Performance data time range: 2024-01-01 11:00:00 to 2024-01-01 12:00:00
# (1 hour of data, 3 hours ago)
```

### 3. 检查数据库

```sql
-- 查看同步任务记录
SELECT
    task_id,
    task_type,
    advertiser_id,
    start_date,
    end_date,
    status,
    result_summary
FROM tt_sync_tasks
WHERE task_type = 'hourly_performance_sync'
ORDER BY created_at DESC
LIMIT 10;

-- 查看成效数据
SELECT
    advertiser_id,
    ad_id,
    stat_time_hour,
    impressions,
    clicks,
    spend
FROM tt_hourly_performance
WHERE stat_time_hour >= NOW() - INTERVAL '6 hours'
ORDER BY stat_time_hour DESC
LIMIT 20;
```

---

## ⚠️ 注意事项

### 1. 向后兼容性

为了向后兼容，保留了旧函数名作为别名：

```python
# 在 src/tasks/sync_tasks.py 中
daily_sync_performance_data = hourly_sync_performance_data
```

这意味着如果有地方还在使用 `daily_sync_performance_data`，仍然可以工作。

### 2. 数据完整性

- **3小时延迟**: 确保 TikTok 已完成数据处理
- **1小时范围**: 符合 API 限制，避免超时
- **每2小时执行**: 平衡实时性和系统负载

### 3. 重启 Celery

修改调度配置后，必须重启 Celery Worker：

```bash
# 停止旧的 Worker
# Ctrl+C 或 kill 进程

# 启动新的 Worker
celery -A celery_worker worker --beat --loglevel=info
```

### 4. 数据覆盖

- 每天执行12次 × 1小时 = 完整覆盖24小时
- 唯一约束 `(ad_id, stat_time_hour)` 避免重复数据
- 如果重复执行，会更新（upsert）而不是插入新记录

---

## 📈 性能优化

### 优点
1. **减少单次数据量**: 1小时 vs 24小时
2. **降低超时风险**: 更小的时间窗口
3. **更快的响应**: 每个广告主处理时间更短
4. **更及时的数据**: 3小时延迟 vs 1天延迟

### 监控建议
```sql
-- 监控同步任务成功率
SELECT
    DATE(created_at) as date,
    task_type,
    status,
    COUNT(*) as count
FROM tt_sync_tasks
WHERE task_type = 'hourly_performance_sync'
  AND created_at >= CURRENT_DATE - INTERVAL '7 days'
GROUP BY DATE(created_at), task_type, status
ORDER BY date DESC, status;

-- 监控数据时效性
SELECT
    MAX(stat_time_hour) as latest_data,
    NOW() - MAX(stat_time_hour) as lag
FROM tt_hourly_performance;
```

---

## 🔧 故障排查

### 问题1: 任务不执行

**症状**: Celery Beat 没有调度任务

**解决**:
```bash
# 检查 Beat 是否运行
celery -A celery_worker inspect active

# 重启 Worker
celery -A celery_worker worker --beat --loglevel=info
```

### 问题2: 时间范围错误

**症状**: 日志显示错误的时间范围

**检查**:
```python
# 在 hourly_sync_performance_data 函数中
# 计算逻辑：当前时间 - 3小时（结束时间）
# 结束时间 - 1小时（开始时间）
```

### 问题3: 数据重复或缺失

**原因**:
- 重复: 任务执行多次
- 缺失: 任务失败或跳过

**检查**:
```sql
-- 检查每小时是否有数据
SELECT
    date_trunc('hour', stat_time_hour) as hour,
    COUNT(*) as record_count
FROM tt_hourly_performance
WHERE stat_time_hour >= CURRENT_DATE - INTERVAL '2 days'
GROUP BY date_trunc('hour', stat_time_hour)
ORDER BY hour DESC;
```

---

## 📞 联系和反馈

如有问题或建议，请在项目中提 Issue 或联系开发团队。

---

**更新日期**: 2026-02-15
**版本**: v2.0 - 小时级同步
**状态**: ✅ 已部署
