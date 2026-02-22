# 定时任务测试使用说明

本文档介绍如何快速测试 TikTok Ads 系统的定时任务。

## 📋 目录

1. [命令行测试](#命令行测试)
2. [API 测试](#api-测试)
3. [测试任务说明](#测试任务说明)

---

## 🖥️ 命令行测试

使用 `test_scheduled_tasks.py` 脚本可以直接在命令行测试定时任务。

### 基本用法

```bash
python test_scheduled_tasks.py --task <任务类型> [其他参数]
```

### 测试示例

#### 1️⃣ 测试更新广告主列表
```bash
python test_scheduled_tasks.py --task update-advertisers
```

**说明**: 模拟每天 01:00 执行的任务，更新所有 token 的广告主列表。

---

#### 2️⃣ 测试同步广告数据
```bash
python test_scheduled_tasks.py --task sync-data
```

**说明**: 模拟每天 02:00 执行的任务，同步 `sync_enabled=True` 的广告主数据（Campaigns、Ad Groups、Ads、Creatives）。

---

#### 3️⃣ 测试同步操作日志
```bash
python test_scheduled_tasks.py --task sync-changelog
```

**说明**: 模拟每天 00:30 执行的任务，同步前天的操作日志。

---

#### 4️⃣ 测试小时级同步成效数据
```bash
python test_scheduled_tasks.py --task sync-performance-hourly
```

**说明**: 模拟每2小时执行的任务，同步3小时前的1小时成效数据，只同步 `sync_enabled=True` 的广告主。

---

#### 5️⃣ 测试每日同步成效数据
```bash
python test_scheduled_tasks.py --task sync-performance-daily
```

**说明**: 模拟每天 03:00 执行的任务，同步昨天完整24小时的成效数据（分2次请求，每次12小时），只同步 `sync_enabled=True` 的广告主。

---

#### 6️⃣ 测试单个广告主同步
```bash
python test_scheduled_tasks.py --task sync-advertiser --advertiser-id 7344928260997824514
```

**说明**: 同步指定广告主的所有数据。

---

#### 6️⃣ 测试成效数据同步（指定时间范围）
```bash
python test_scheduled_tasks.py --task sync-performance \
    --advertiser-id 7344928260997824514 \
    --start "2024-01-01 00:00:00" \
    --end "2024-01-02 00:00:00"
```

**说明**: 同步指定时间范围的小时级成效数据。

---

#### 7️⃣ 测试 Changelog 同步（指定时间范围）
```bash
python test_scheduled_tasks.py --task sync-changelog-range \
    --advertiser-id 7344928260997824514 \
    --start "2024-01-01 00:00:00" \
    --end "2024-01-02 00:00:00"
```

**说明**: 同步指定时间范围的操作日志。

---

## 🌐 API 测试

启动 Web 应用后，可以通过 HTTP 请求测试定时任务。

### 启动应用

```bash
python run.py
```

访问文档页面: http://localhost:8000/docs

### API 端点

#### 查看所有测试端点信息
```bash
GET http://localhost:8000/test/info
```

#### 1️⃣ 测试更新广告主列表
```bash
POST http://localhost:8000/test/task/update-advertisers
```

**cURL 示例**:
```bash
curl -X POST http://localhost:8000/test/task/update-advertisers
```

---

#### 2️⃣ 测试同步广告数据
```bash
POST http://localhost:8000/test/task/sync-data
```

**cURL 示例**:
```bash
curl -X POST http://localhost:8000/test/task/sync-data
```

---

#### 3️⃣ 测试同步操作日志
```bash
POST http://localhost:8000/test/task/sync-changelog
```

**cURL 示例**:
```bash
curl -X POST http://localhost:8000/test/task/sync-changelog
```

---

#### 4️⃣ 测试小时级同步成效数据
```bash
POST http://localhost:8000/test/task/sync-performance-hourly
```

**cURL 示例**:
```bash
curl -X POST http://localhost:8000/test/task/sync-performance-hourly
```

---

#### 5️⃣ 测试每日同步成效数据
```bash
python test_scheduled_tasks.py --task sync-performance-daily
```

**说明**: 模拟每天 03:00 执行的任务，同步昨天完整24小时的成效数据（分2次请求，每次12小时），只同步 `sync_enabled=True` 的广告主。

---

#### 6️⃣ 测试单个广告主同步
```bash
POST http://localhost:8000/test/task/sync-advertiser/{advertiser_id}
```

**cURL 示例**:
```bash
curl -X POST http://localhost:8000/test/task/sync-advertiser/7344928260997824514
```

---

#### 6️⃣ 测试成效数据同步（指定时间范围）
```bash
POST http://localhost:8000/test/task/sync-performance/{advertiser_id}?start_datetime=2024-01-01%2000:00:00&end_datetime=2024-01-02%2000:00:00
```

**cURL 示例**:
```bash
curl -X POST "http://localhost:8000/test/task/sync-performance/7344928260997824514?start_datetime=2024-01-01%2000:00:00&end_datetime=2024-01-02%2000:00:00"
```

---

#### 7️⃣ 测试 Changelog 同步（指定时间范围）
```bash
POST http://localhost:8000/test/task/sync-changelog/{advertiser_id}?start_time=2024-01-01%2000:00:00&end_time=2024-01-02%2000:00:00
```

**cURL 示例**:
```bash
curl -X POST "http://localhost:8000/test/task/sync-changelog/7344928260997824514?start_time=2024-01-01%2000:00:00&end_time=2024-01-02%2000:00:00"
```

---

## 📝 测试任务说明

### 定时任务调度时间

| 任务 | 时间 | 频率 | 说明 |
|------|------|------|------|
| `daily_update_advertiser_list` | 01:00 | 每天 | 更新所有 token 的广告主列表 |
| `daily_sync_advertiser_data` | 02:00 | 每天 | 同步 `sync_enabled=True` 的广告主数据 |
| `daily_sync_changelog` | 00:30 | 每天 | 同步前天的操作日志 |
| `hourly_sync_performance_data` | 每2小时 | 每2小时 (:00) | 同步3小时前的1小时成效数据（`sync_enabled=True`） |

**成效数据同步说明**:
- 任务4 每2小时执行一次（如 00:00, 02:00, 04:00, 06:00...）
- 每次同步3小时前的1小时数据
- 例如：14:00执行时，同步 11:00-12:00 的数据
- 3小时延迟确保数据完整性

### 重要提示

1. **sync_enabled 字段**:
   - Task 2、Task 3 和 Task 4 只会同步 `sync_enabled=True` 的广告主
   - 新部署后需要手动设置：
     ```sql
     UPDATE tt_advertisers SET sync_enabled = TRUE WHERE advertiser_id = 'xxx';
     ```

2. **执行时间**:
   - 命令行和 API 测试都是同步执行，会阻塞直到完成
   - 生产环境中应通过 Celery Beat 自动调度

3. **测试环境**:
   - 建议在测试环境中使用这些测试功能
   - 生产环境请谨慎使用，避免数据冲突

---

## 🔍 查看执行结果

### 检查日志
```bash
# 查看应用日志
tail -f logs/app.log

# 查看 Celery 日志
# (如果通过 Celery 执行)
```

### 检查数据库
```sql
-- 查看同步任务记录
SELECT * FROM tt_sync_tasks ORDER BY created_at DESC LIMIT 10;

-- 查看广告主列表
SELECT advertiser_id, advertiser_name, sync_enabled FROM tt_advertisers;

-- 查看 Campaigns 数量
SELECT COUNT(*) FROM tt_campaigns;

-- 查看 Changelog 数量
SELECT COUNT(*) FROM tt_changelogs;
```

---

## ⚠️ 注意事项

1. **首次运行前**:
   - 确保 Docker 容器已启动（PostgreSQL + Redis）
   - 确保数据库表已创建
   - 确保已完成 OAuth 授权并获取 access_token

2. **数据依赖**:
   - Task 2 依赖 Task 1（需要先有广告主列表）
   - Task 3 依赖 Task 1（需要先有广告主列表）

3. **执行顺序建议**:
   ```
   1. 首次部署: 完成 OAuth 授权
   2. 手动执行: test update-advertisers
   3. 设置 sync_enabled: 将需要同步的广告主标记为 TRUE
   4. 手动执行: test sync-data
   5. 手动执行: test sync-changelog
   ```

---

## 🎯 快速开始示例

```bash
# 1. 启动 Docker 服务
docker-compose up -d

# 2. 启动 Web 应用（另一个终端）
python run.py

# 3. 启动 Celery Worker（另一个终端）
celery -A celery_worker worker --beat --loglevel=info

# 4. 完成 OAuth 授权（浏览器访问）
# http://localhost:8000/auth/login

# 5. 测试更新广告主列表
python test_scheduled_tasks.py --task update-advertisers

# 6. 设置需要同步的广告主
psql -h localhost -p 5432 -U socialbooster -d socialbooster
# > UPDATE tt_advertisers SET sync_enabled = TRUE WHERE advertiser_id = 'xxx';

# 7. 测试同步广告数据
python test_scheduled_tasks.py --task sync-data
```

---

## 📞 问题排查

### 常见错误

1. **No active access token found**
   - 原因: 未完成 OAuth 授权
   - 解决: 访问 `/auth/login` 完成授权

2. **No advertisers marked for sync**
   - 原因: 没有广告主的 `sync_enabled=True`
   - 解决: 执行 SQL 更新 `sync_enabled` 字段

3. **Database connection error**
   - 原因: PostgreSQL 未启动
   - 解决: 检查 Docker 容器状态

4. **Redis connection error**
   - 原因: Redis 未启动或密码错误
   - 解决: 检查 Docker 容器状态和配置文件

---

## 📚 相关文件

- 测试脚本: [test_scheduled_tasks.py](../test_scheduled_tasks.py)
- API 端点: [src/api/test_tasks.py](../src/api/test_tasks.py)
- 定时任务: [src/tasks/sync_tasks.py](../src/tasks/sync_tasks.py)
- Celery 配置: [src/tasks/celery_app.py](../src/tasks/celery_app.py)
