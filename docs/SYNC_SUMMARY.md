# 成效数据同步 - 快速参考

## 🎯 同步策略（最终版本）

### 策略1: 小时级实时同步 ⏱️
```
任务: hourly_sync_performance_data
频率: 每小时 :00
范围: 最近3小时
示例: 14:00执行 → 同步 11:00-14:00
```

### 策略2: 每日完整同步 📅
```
任务: daily_sync_performance_data
频率: 每天 03:00
范围: 昨天24小时，分2次请求
示例: 03:00执行 → 请求1: 昨天00:00-12:00
                → 请求2: 昨天12:00-24:00
```

---

## ⏰ 完整调度表

| 时间 | 任务 | 说明 |
|------|------|------|
| 00:30 | daily_sync_changelog | 同步前天操作日志 |
| 01:00 | daily_update_advertiser_list | 更新广告主列表 |
| 02:00 | daily_sync_advertiser_data | 同步广告数据 |
| **03:00** | **daily_sync_performance_data** | **同步昨天24h成效数据（2次请求）** |
| **每小时** | **hourly_sync_performance_data** | **同步最近3h成效数据** |

---

## 🚀 快速测试

```bash
# 小时级同步
python test_scheduled_tasks.py --task sync-performance-hourly
curl -X POST http://localhost:8000/test/task/sync-performance-hourly

# 每日同步
python test_scheduled_tasks.py --task sync-performance-daily
curl -X POST http://localhost:8000/test/task/sync-performance-daily
```

---

## ✅ 为什么这样设计？

1. **小时级同步**: 实时性，数据延迟最多3小时
2. **每日同步**: 完整性，确保完整的24小时数据
3. **双重保障**: 容错能力，互相补充
4. **符合限制**: 每次请求 ≤ 12小时

---

## 📝 数据不重复

唯一约束 `(ad_id, stat_time_hour)` 确保：
- 重复数据自动更新（upsert）
- 两种同步不会产生重复记录

---

## 📂 详细文档

- [完整说明](PERFORMANCE_SYNC_FINAL.md)
- [测试指南](TESTING_TASKS.md)

---

**状态**: ✅ 已完成并测试
