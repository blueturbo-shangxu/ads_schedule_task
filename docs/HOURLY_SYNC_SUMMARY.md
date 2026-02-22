# 成效数据同步任务 - 快速参考

## 🎯 核心变更

由于 TikTok API 限制 **时间范围不能超过12小时**，将同步策略调整为：

| 项目 | 旧方案 ❌ | 新方案 ✅ |
|-----|---------|---------|
| **任务名** | daily_sync_performance_data | hourly_sync_performance_data |
| **执行频率** | 每天一次（03:00） | 每2小时一次 |
| **同步范围** | 昨天24小时 | 3小时前的1小时 |
| **时间限制** | 超限（24小时 > 12小时） | 符合（1小时 < 12小时） |

---

## ⏰ 执行时间表

```
00:00 → 同步 21:00-22:00 (前一天晚上)
02:00 → 同步 23:00-00:00 (前一天晚上)
04:00 → 同步 01:00-02:00 (当天凌晨)
06:00 → 同步 03:00-04:00 (当天凌晨)
08:00 → 同步 05:00-06:00 (当天早上)
10:00 → 同步 07:00-08:00 (当天早上)
12:00 → 同步 09:00-10:00 (当天上午)
14:00 → 同步 11:00-12:00 (当天中午)
16:00 → 同步 13:00-14:00 (当天下午)
18:00 → 同步 15:00-16:00 (当天下午)
20:00 → 同步 17:00-18:00 (当天傍晚)
22:00 → 同步 19:00-20:00 (当天晚上)
```

**要点**：每次同步1小时数据，延迟3小时，一天12次覆盖完整24小时

---

## 🚀 快速测试

```bash
# 命令行测试
python test_scheduled_tasks.py --task sync-performance-hourly

# API 测试
curl -X POST http://localhost:8000/test/task/sync-performance-hourly

# 查看所有测试
curl http://localhost:8000/test/info
```

---

## 📝 Celery 配置

```python
# 在 src/tasks/celery_app.py
'hourly-sync-performance-data': {
    'task': 'tasks.hourly_sync_performance_data',
    'schedule': crontab(minute=0, hour='*/2'),  # 每2小时
}
```

---

## ✅ 启动 Celery

```bash
# 启动 Worker + Beat
celery -A celery_worker worker --beat --loglevel=info
```

---

## 🔍 验证数据

```sql
-- 查看最近同步的任务
SELECT * FROM tt_sync_tasks
WHERE task_type = 'hourly_performance_sync'
ORDER BY created_at DESC LIMIT 5;

-- 查看最新的成效数据
SELECT
    MAX(stat_time_hour) as latest_data,
    COUNT(*) as total_records
FROM tt_hourly_performance;
```

---

## 📂 详细文档

- [完整更新说明](UPDATE_HOURLY_SYNC.md)
- [测试使用指南](TESTING_TASKS.md)

---

**更新时间**: 2026-02-15
**状态**: ✅ 已完成
