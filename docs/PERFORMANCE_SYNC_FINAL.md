# 成效数据同步任务 - 最终方案

## 🎯 同步策略

为了符合 TikTok API 的 **12小时时间范围限制**，采用双重同步策略：

### 策略 1: 小时级实时同步 ⏱️
- **任务名称**: `hourly_sync_performance_data`
- **执行频率**: 每小时一次
- **同步范围**: 最近3小时的数据
- **目的**: 实时同步，确保数据及时性

### 策略 2: 每日完整同步 📅
- **任务名称**: `daily_sync_performance_data`
- **执行频率**: 每天 03:00
- **同步范围**: 昨天完整24小时，分2次请求
  - 请求1: 00:00-12:00 (12小时)
  - 请求2: 12:00-24:00 (12小时)
- **目的**: 确保数据完整性，补充可能遗漏的数据

---

## ⏰ 完整任务调度表

| 序号 | 任务 | 时间 | 频率 | 说明 |
|-----|------|------|------|------|
| 1 | `daily_update_advertiser_list` | 01:00 | 每天 | 更新广告主列表 |
| 2 | `daily_sync_advertiser_data` | 02:00 | 每天 | 同步广告数据 |
| 3 | `daily_sync_changelog` | 00:30 | 每天 | 同步操作日志（前天） |
| **4** | **`hourly_sync_performance_data`** | **每小时 :00** | **每小时** | **同步最近3小时成效数据** |
| **5** | **`daily_sync_performance_data`** | **03:00** | **每天** | **同步昨天24小时成效数据** |

---

## 📊 同步示例

### 小时级同步
```
00:00 → 同步 21:00-00:00 (昨天21点到现在)
01:00 → 同步 22:00-01:00 (昨天22点到现在)
02:00 → 同步 23:00-02:00 (昨天23点到现在)
03:00 → 同步 00:00-03:00 (今天0点到现在)
...
14:00 → 同步 11:00-14:00 (今天11点到现在)
```

### 每日同步
```
03:00 执行:
  → 请求1: 昨天 00:00-12:00 (12小时)
  → 请求2: 昨天 12:00-24:00 (12小时)
```

---

## 🔧 配置说明

### Celery Beat 配置
```python
# 在 src/tasks/celery_app.py
beat_schedule={
    # Task 4: 小时级同步
    'hourly-sync-performance-data': {
        'task': 'tasks.hourly_sync_performance_data',
        'schedule': crontab(minute=0),  # 每小时
    },
    # Task 5: 每日同步
    'daily-sync-performance-data': {
        'task': 'tasks.daily_sync_performance_data',
        'schedule': crontab(hour=3, minute=0),  # 每天03:00
    },
}
```

---

## 🚀 快速测试

### 命令行测试
```bash
# 测试小时级同步
python test_scheduled_tasks.py --task sync-performance-hourly

# 测试每日同步
python test_scheduled_tasks.py --task sync-performance-daily
```

### API 测试
```bash
# 小时级同步
curl -X POST http://localhost:8000/test/task/sync-performance-hourly

# 每日同步
curl -X POST http://localhost:8000/test/task/sync-performance-daily
```

---

## ✅ 优点分析

### 小时级同步优点
1. ✅ **实时性**: 每小时更新，数据延迟最多3小时
2. ✅ **覆盖重叠**: 3小时窗口确保不遗漏数据
3. ✅ **符合限制**: 3小时 < 12小时限制

### 每日同步优点
1. ✅ **完整性**: 确保完整的24小时数据
2. ✅ **补充机制**: 修正可能遗漏或错误的数据
3. ✅ **符合限制**: 2次请求，每次12小时

### 组合策略优点
1. ✅ **实时 + 完整**: 兼顾实时性和完整性
2. ✅ **容错能力**: 小时级失败可由每日同步补充
3. ✅ **数据一致**: 唯一约束确保不重复

---

## 📝 数据去重

数据库表 `tt_hourly_performance` 有唯一约束：
```sql
UNIQUE (ad_id, stat_time_hour)
```

**效果**:
- 重复的数据会自动更新（upsert）
- 小时级和每日同步不会产生重复记录
- 后执行的同步会覆盖先前的数据

---

## 🔍 监控建议

### 检查小时级同步
```sql
-- 查看最近3小时的数据
SELECT
    MAX(stat_time_hour) as latest_hour,
    COUNT(DISTINCT advertiser_id) as advertisers,
    COUNT(*) as records
FROM tt_hourly_performance
WHERE stat_time_hour >= NOW() - INTERVAL '3 hours';
```

### 检查每日同步
```sql
-- 查看昨天的完整数据
SELECT
    DATE(stat_time_hour) as date,
    COUNT(DISTINCT EXTRACT(HOUR FROM stat_time_hour)) as hours_covered,
    COUNT(*) as records
FROM tt_hourly_performance
WHERE DATE(stat_time_hour) = CURRENT_DATE - INTERVAL '1 day'
GROUP BY DATE(stat_time_hour);
-- 期望: hours_covered = 24
```

### 检查同步任务状态
```sql
SELECT
    task_type,
    COUNT(*) as total,
    SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed,
    SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed
FROM tt_sync_tasks
WHERE created_at >= CURRENT_DATE - INTERVAL '7 days'
GROUP BY task_type;
```

---

## ⚠️ 注意事项

1. **启动 Celery**
   ```bash
   celery -A celery_worker worker --beat --loglevel=info
   ```

2. **设置 sync_enabled**
   ```sql
   UPDATE tt_advertisers SET sync_enabled = TRUE WHERE advertiser_id = 'xxx';
   ```

3. **监控日志**
   ```bash
   tail -f logs/app.log
   ```

4. **检查 API 限制**
   - 确保每次请求 < 12小时
   - 注意 QPS 限制

---

## 📚 相关文档

- [测试使用指南](TESTING_TASKS.md)
- [Celery 配置](../src/tasks/celery_app.py)
- [同步任务代码](../src/tasks/sync_tasks.py)

---

**更新时间**: 2026-02-15
**版本**: v3.0 - 双重同步策略
**状态**: ✅ 已完成
