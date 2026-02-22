# 新增定时任务：每日同步成效数据

## 📋 更新内容

### 1. 新增定时任务

**任务名称**: `daily_sync_performance_data`

**调度时间**: 每天 **03:00**

**功能说明**:
- 自动同步昨天（前一天）的小时级成效数据
- 只同步 `sync_enabled=TRUE` 的广告主
- 同步数据到 `tt_hourly_performance` 表
- 记录同步任务状态到 `tt_sync_tasks` 表

**同步时间范围**:
- 开始时间: 昨天 00:00:00
- 结束时间: 今天 00:00:00

---

## 📂 修改的文件

### 核心代码
1. **[src/tasks/sync_tasks.py](../src/tasks/sync_tasks.py)**
   - 新增 `daily_sync_performance_data()` 函数
   - 位置: 文件末尾，在 `daily_sync_changelog` 之后

2. **[src/tasks/celery_app.py](../src/tasks/celery_app.py)**
   - 在 `beat_schedule` 中添加新任务调度配置
   - 调度时间: `crontab(hour=3, minute=0)`

### 测试工具
3. **[test_scheduled_tasks.py](../test_scheduled_tasks.py)**
   - 添加 `test_sync_performance_daily()` 测试函数
   - 更新命令行参数支持 `--task sync-performance-daily`

4. **[src/api/test_tasks.py](../src/api/test_tasks.py)**
   - 添加 `/test/task/sync-performance-daily` API 端点
   - 更新 `/test/info` 端点，包含新任务信息

### 文档
5. **[docs/TESTING_TASKS.md](../docs/TESTING_TASKS.md)**
   - 更新测试示例，添加新任务 4
   - 更新任务调度时间表
   - 重新编号后续任务

---

## 🕐 完整任务调度时间表

| 序号 | 任务 | 时间 | 频率 | 说明 |
|-----|------|------|------|------|
| 1 | `daily_update_advertiser_list` | 01:00 | 每天 | 更新所有 token 的广告主列表 |
| 2 | `daily_sync_advertiser_data` | 02:00 | 每天 | 同步广告数据（Campaigns、Ad Groups、Ads、Creatives） |
| 3 | `daily_sync_changelog` | 00:30 | 每天 | 同步前天的操作日志 |
| 4 | `daily_sync_performance_data` | **03:00** | 每天 | **同步昨天的小时级成效数据（新增）** |

---

## 🚀 使用方法

### 命令行测试

```bash
# 测试新的定时任务
python test_scheduled_tasks.py --task sync-performance-daily
```

### API 测试

```bash
# 使用 cURL
curl -X POST http://localhost:8000/test/task/sync-performance-daily

# 或访问 Swagger 文档
# http://localhost:8000/docs
```

### 查看任务信息

```bash
# 获取所有可用测试端点
curl http://localhost:8000/test/info
```

---

## 🔍 任务执行逻辑

```python
# 伪代码示例
def daily_sync_performance_data():
    # 1. 计算时间范围（昨天）
    start_time = 昨天 00:00:00
    end_time = 今天 00:00:00

    # 2. 获取所有 sync_enabled=TRUE 的广告主
    advertisers = SELECT * FROM tt_advertisers WHERE sync_enabled = TRUE

    # 3. 获取每个广告主的 access_token
    # 4. 对每个广告主调用 PerformanceService.sync_hourly_performance()
    for advertiser in advertisers:
        sync_hourly_performance(
            advertiser_id=advertiser.id,
            start_datetime=start_time,
            end_datetime=end_time
        )

    # 5. 记录同步结果到 tt_sync_tasks 表
```

---

## ⚠️ 注意事项

1. **前置条件**:
   - 确保已完成 OAuth 授权
   - 确保广告主的 `sync_enabled=TRUE`
   - 确保 Token 有效且未过期

2. **数据范围**:
   - 只同步昨天的数据，避免数据延迟问题
   - 使用小时级粒度（hourly）

3. **性能考虑**:
   - 任务按广告主顺序执行（串行）
   - 每个广告主的同步是独立的
   - 失败的广告主不影响其他广告主

4. **时间选择**:
   - 选择 03:00 是因为：
     - 01:00: 更新广告主列表
     - 02:00: 同步广告数据
     - 03:00: 同步成效数据（依赖前两个任务）

---

## 📊 数据表说明

### tt_hourly_performance
- **用途**: 存储小时级成效数据
- **主要字段**: advertiser_id, ad_id, stat_time_hour, impressions, clicks, spend, etc.
- **唯一约束**: (ad_id, stat_time_hour)

### tt_sync_tasks
- **用途**: 记录同步任务状态
- **任务类型**: `daily_performance_sync`
- **记录内容**: 任务ID、广告主ID、时间范围、同步结果、错误信息

---

## 📞 问题排查

### 常见问题

1. **No advertisers marked for sync**
   - 原因: 没有广告主的 `sync_enabled=TRUE`
   - 解决:
     ```sql
     UPDATE tt_advertisers SET sync_enabled = TRUE WHERE advertiser_id = 'xxx';
     ```

2. **No active access token found**
   - 原因: Token 过期或未授权
   - 解决: 重新完成 OAuth 授权

3. **Task timeout**
   - 原因: 数据量太大或网络延迟
   - 解决: 检查 `task_time_limit` 配置（默认 2 小时）

---

## ✅ 验证步骤

```bash
# 1. 启动 Celery Worker
celery -A celery_worker worker --beat --loglevel=info

# 2. 手动测试任务
python test_scheduled_tasks.py --task sync-performance-daily

# 3. 检查数据库
psql -h localhost -p 5432 -U socialbooster -d socialbooster

# 查看同步任务记录
SELECT * FROM tt_sync_tasks
WHERE task_type = 'daily_performance_sync'
ORDER BY created_at DESC LIMIT 5;

# 查看成效数据
SELECT COUNT(*) FROM tt_hourly_performance
WHERE stat_time_hour >= CURRENT_DATE - INTERVAL '1 day'
  AND stat_time_hour < CURRENT_DATE;
```

---

## 📚 相关文档

- [定时任务测试文档](TESTING_TASKS.md)
- [Celery 配置文件](../src/tasks/celery_app.py)
- [同步任务代码](../src/tasks/sync_tasks.py)
- [成效数据服务](../src/services/performance_service.py)
