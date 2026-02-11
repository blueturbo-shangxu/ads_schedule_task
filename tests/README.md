# 数据同步功能测试文档

## 📋 测试概述

本测试套件针对 TikTok Ads 数据同步系统的核心功能进行全面测试，包括：
- 广告账号信息同步
- Campaign（广告系列）同步
- AdGroup（广告组）同步
- Ad（广告）同步
- Creative（素材）同步
- HourlyPerformance（小时级成效数据）同步

## 🎯 测试目标

1. **功能完整性**: 验证所有同步功能正常工作
2. **数据准确性**: 验证同步的数据完整且正确
3. **性能指标**: 统计各操作的执行耗时
4. **容错能力**: 验证断点续传和错误处理
5. **Redis 集成**: 验证进度跟踪功能

## 📝 测试用例清单

### Test 1: test_01_sync_advertiser_info
**测试目标**: 同步广告账号信息

**验证点**:
- ✅ API 调用成功
- ✅ 数据正确入库到 `tt_advertisers` 表
- ✅ `raw_data` 字段包含完整 API 返回数据
- ✅ 必填字段完整（advertiser_name, currency, timezone 等）

**预期耗时**: 1-5 秒

---

### Test 2: test_02_sync_campaigns
**测试目标**: 同步 Campaign 数据

**验证点**:
- ✅ 分页获取所有 Campaign 数据
- ✅ 实时入库（每页立即提交）
- ✅ 显示进度百分比
- ✅ Redis 保存同步进度
- ✅ `raw_data` 字段完整
- ✅ 关联 `advertiser_id` 正确

**预期耗时**: 10-60 秒（取决于数据量）

**日志示例**:
```
[campaigns] Fetching page 5/10 (50.0%) for advertiser 7344928260997824514
[campaigns] Page 5/10 completed: 100/100 items synced, 2.15s elapsed | Progress: 50.0% (pages), 50.0% (items, 500/1000)
```

---

### Test 3: test_03_sync_adgroups
**测试目标**: 同步 AdGroup 数据

**验证点**:
- ✅ 分页获取所有 AdGroup 数据
- ✅ 实时入库
- ✅ 关联 `campaign_id` 和 `advertiser_id` 正确
- ✅ `raw_data` 完整
- ✅ 进度显示和 Redis 跟踪

**预期耗时**: 20-120 秒

---

### Test 4: test_04_sync_ads
**测试目标**: 同步 Ad 数据

**验证点**:
- ✅ 分页获取所有 Ad 数据
- ✅ 实时入库
- ✅ 关联 `adgroup_id`, `campaign_id`, `advertiser_id` 正确
- ✅ `image_ids` 和 `video_id` 字段正确提取
- ✅ `raw_data` 完整
- ✅ 统计有素材的 Ad 数量

**预期耗时**: 30-300 秒

**统计信息**:
- 总 Ad 数量
- 含图片素材的 Ad 数量
- 含视频素材的 Ad 数量

---

### Test 5: test_05_sync_creatives
**测试目标**: 同步素材数据（图片 + 视频）

**验证点**:
- ✅ 分页获取图片和视频素材
- ✅ 两阶段同步（image → video）
- ✅ 实时入库
- ✅ `type` 字段正确（'image' 或 'video'）
- ✅ `raw_data` 完整
- ✅ 断点续传支持（包含 stage 字段）

**预期耗时**: 30-300 秒

**日志示例**:
```
[creatives] Starting sync for advertiser 7344928260997824514 from page 1, stage: image
[creatives][image] Page 3/5 completed: 100/100 items synced, 2.15s elapsed | Progress: 60.0% (pages)
[creatives] Image creatives sync completed: 500 items
[creatives] Starting video creatives sync
[creatives][video] Page 2/3 completed: 100/100 items synced, 2.20s elapsed | Progress: 66.7% (pages)
```

---

### Test 6: test_06_sync_hourly_performance
**测试目标**: 同步指定时间段的成效数据（最近12小时）

**验证点**:
- ✅ 同步指定时间范围的数据
- ✅ 批量入库（每100条提交）
- ✅ `raw_data` 包含完整指标
- ✅ 时间范围过滤正确
- ✅ 关键指标完整（impressions, clicks, spend, ctr 等）

**预期耗时**: 20-180 秒

**时间范围**: 默认最近12小时
**数据验证**: 查询数据库中指定时间范围的记录数

---

### Test 7: test_07_full_sync_pipeline
**测试目标**: 完整同步流程测试

**同步步骤**:
1. Advertiser 信息
2. Campaigns
3. AdGroups
4. Ads
5. Creatives
6. Performance（最近12小时）

**验证点**:
- ✅ 所有步骤按顺序成功执行
- ✅ 每个步骤的耗时统计
- ✅ 数据关联完整性
- ✅ 总耗时统计

**预期耗时**: 2-30 分钟（取决于数据量）

**输出示例**:
```
Pipeline Summary:
  - advertiser    :   2.15s | Synced: N/A
  - campaigns     :  45.30s | Synced: 1000
  - adgroups      :  78.50s | Synced: 5000
  - ads           : 156.20s | Synced: 15000
  - creatives     : 201.40s | Synced: 8000
  - performance   :  89.30s | Synced: 50000
==================================================
  Total Duration: 572.85s
```

---

### Test 8: test_08_sync_with_resume
**测试目标**: 断点续传功能测试

**测试流程**:
1. 第一次完整同步（验证进度清除）
2. 模拟中断（人工设置进度）
3. 第二次同步（验证从断点继续）

**验证点**:
- ✅ Redis 进度正确保存
- ✅ 同步完成后进度被清除
- ✅ 从断点处正确恢复
- ✅ 进度信息完整（page, total_page, total_synced 等）

**预期耗时**: 20-120 秒

---

### Test 9: test_09_redis_connection
**测试目标**: Redis 连接测试

**验证点**:
- ✅ Redis ping 成功
- ✅ 数据设置和获取正常
- ✅ 过期时间设置正确
- ✅ 连接参数正确

**预期耗时**: < 1 秒

---

## 🚀 运行测试

### 运行所有测试
```bash
cd /g/work/ads_schedue_task
python tests/test_data_sync.py
```

### 运行指定测试
```bash
python tests/run_tests.py test_01_sync_advertiser_info
python tests/run_tests.py test_02_sync_campaigns
python tests/run_tests.py test_06_sync_hourly_performance
```

### 使用自定义 Advertiser ID
```bash
python tests/run_tests.py --advertiser 7578838975251742737
```

### 详细输出模式
```bash
python tests/run_tests.py --verbose
```

---

## 📊 测试报告

### 控制台输出

测试完成后会在控制台输出详细报告：

```
================================================================================
Test Execution Report
================================================================================
Test: test_01_sync_advertiser_info           | Status: PASS       | Time: 2.35s | Synced: 1
Test: test_02_sync_campaigns                 | Status: PASS       | Time: 45.12s | Synced: 1000
Test: test_03_sync_adgroups                  | Status: PASS       | Time: 78.45s | Synced: 5000
Test: test_04_sync_ads                       | Status: PASS       | Time: 156.78s | Synced: 15000
Test: test_05_sync_creatives                 | Status: PASS       | Time: 201.23s | Synced: 8000
Test: test_06_sync_hourly_performance        | Status: PASS       | Time: 89.56s | Synced: 50000
Test: test_07_full_sync_pipeline             | Status: PASS       | Time: 572.89s | Synced: N/A
Test: test_08_sync_with_resume               | Status: PASS       | Time: 34.67s | Synced: N/A
Test: test_09_redis_connection               | Status: PASS       | Time: 0.45s | Synced: N/A
================================================================================
Total Tests: 9
Total Time: 1181.50s
Average Time: 131.28s
================================================================================
```

### JSON 报告

测试完成后会生成 JSON 格式的详细报告：`tests/test_report.json`

```json
{
  "test_suite": "Data Sync Test Suite",
  "advertiser_id": "7344928260997824514",
  "execution_time": "2024-02-05T10:30:00.000000+00:00",
  "total_tests": 9,
  "total_duration": 1181.50,
  "average_duration": 131.28,
  "results": [
    {
      "name": "test_01_sync_advertiser_info",
      "status": "PASS",
      "duration": 2.35,
      "synced_count": 1,
      "advertiser_name": "Test Advertiser",
      "currency": "USD"
    },
    {
      "name": "test_02_sync_campaigns",
      "status": "PASS",
      "duration": 45.12,
      "synced_count": 1000,
      "failed_count": 0,
      "db_count": 1000
    }
    // ... 其他测试结果
  ]
}
```

---

## 📈 性能基准

基于数据量的预期耗时（参考值）：

| 操作 | 数据量 | 预期耗时 | 备注 |
|------|--------|----------|------|
| Advertiser | 1 条 | 1-5s | 单条记录 |
| Campaigns | 1000 条 | 30-60s | 10页，每页100条 |
| AdGroups | 5000 条 | 60-120s | 50页 |
| Ads | 15000 条 | 150-300s | 150页 |
| Creatives | 8000 条 | 180-360s | 图片+视频两阶段 |
| Performance | 50000 条 | 60-180s | 12小时数据 |
| **Full Pipeline** | 全部 | **8-30分钟** | 完整流程 |

**注意**: 实际耗时取决于：
- 网络速度
- TikTok API 响应速度
- 数据库性能
- Redis 性能
- 数据量大小

---

## 🔧 故障排查

### 常见问题

#### 1. Redis 连接失败
**错误**: `Redis connection failed`

**解决方案**:
- 检查 Redis 服务是否启动
- 检查 `conf/config.yaml` 中的 Redis 配置
- 验证网络连接和防火墙设置

```bash
redis-cli -h 10.0.0.216 -p 16379 -a kFXhMZHT8T ping
```

#### 2. 数据库连接失败
**错误**: `Database connection failed`

**解决方案**:
- 检查数据库服务是否启动
- 验证 `conf/config.yaml` 中的数据库配置
- 检查数据库用户权限

```bash
psql -h db.office.pg.domob-inc.cn -p 5433 -U socialbooster -d socialbooster -c "SELECT 1"
```

#### 3. API 调用失败
**错误**: `TikTok API error: 40002`

**解决方案**:
- 检查 access token 是否有效
- 验证 advertiser_id 是否正确
- 检查 API 权限

#### 4. 测试超时
**原因**: 数据量过大导致测试超时

**解决方案**:
- 调整 `test_config.py` 中的超时设置
- 使用更小的时间范围测试 Performance 数据
- 跳过耗时的完整流程测试

---

## 📚 相关文档

- [SYNC_REFACTOR_COMPLETE.md](../SYNC_REFACTOR_COMPLETE.md) - 同步重构完成报告
- [SYNC_UPGRADE_PROGRESS.md](../SYNC_UPGRADE_PROGRESS.md) - 同步升级文档
- [SYNC_REFACTOR_PLAN.md](../SYNC_REFACTOR_PLAN.md) - 重构技术方案

---

## 🎓 最佳实践

### 开发环境测试
```bash
# 使用测试账号
python tests/run_tests.py --advertiser 7344928260997824514

# 只运行快速测试（跳过完整流程）
python tests/run_tests.py test_01_sync_advertiser_info
python tests/run_tests.py test_02_sync_campaigns
python tests/run_tests.py test_09_redis_connection
```

### 生产环境验证
```bash
# 使用生产账号运行完整测试
python tests/run_tests.py --advertiser <production_advertiser_id>

# 查看测试报告
cat tests/test_report.json | python -m json.tool
```

### CI/CD 集成
```bash
# 在 CI/CD pipeline 中运行
python tests/test_data_sync.py
if [ $? -eq 0 ]; then
    echo "All tests passed"
else
    echo "Tests failed"
    exit 1
fi
```

---

**创建日期**: 2024-02-05
**默认测试账号**: 7344928260997824514
**维护者**: TikTok Ads Data Sync Team
