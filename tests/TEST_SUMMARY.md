# 数据同步功能测试套件 - 完成总结

## ✅ 已创建的测试文件

### 核心测试文件
1. **tests/test_data_sync.py** - 主测试文件
   - 包含 9 个完整的测试用例
   - 自动统计执行耗时
   - 生成 JSON 格式测试报告

2. **tests/run_tests.py** - 测试运行脚本
   - 支持运行所有测试或指定测试
   - 支持自定义 advertiser_id
   - 支持详细输出模式

3. **tests/test_config.py** - 测试配置文件
   - 默认测试账号配置
   - 超时设置
   - 预期数据量配置

### 文档文件
4. **tests/README.md** - 完整测试文档
   - 详细的测试用例说明
   - 运行方法和参数
   - 故障排查指南
   - 性能基准参考

5. **tests/QUICK_REFERENCE.md** - 快速参考
   - 测试用例速查表
   - 常用命令
   - 快速验证方法

### 辅助脚本
6. **tests/run_tests.bat** - Windows 批处理脚本
7. **tests/run_tests.sh** - Linux/Mac Shell 脚本
8. **tests/__init__.py** - Python 包初始化文件

---

## 📋 测试用例详情

### Test 1: 同步广告账号信息
```python
test_01_sync_advertiser_info()
```
- **测试内容**: 同步单个广告账号的基本信息
- **验证点**:
  - API 调用成功
  - 数据入库 tt_advertisers 表
  - raw_data 字段包含完整数据
  - 必填字段完整（name, currency, timezone, status）
- **预期耗时**: 1-5 秒
- **数据量**: 1 条记录

---

### Test 2: 同步 Campaign 数据
```python
test_02_sync_campaigns()
```
- **测试内容**: 分页同步所有 Campaign 数据
- **验证点**:
  - 分页获取数据
  - 每页立即提交
  - 显示进度百分比
  - Redis 保存进度
  - raw_data 完整
  - advertiser_id 关联正确
- **预期耗时**: 10-60 秒
- **数据量**: 取决于账号（通常 10-1000 条）
- **日志示例**:
  ```
  [campaigns] Total 500 items across 5 pages
  [campaigns] Page 3/5 completed | Progress: 60.0% (pages), 60.0% (items, 300/500)
  ```

---

### Test 3: 同步 AdGroup 数据
```python
test_03_sync_adgroups()
```
- **测试内容**: 分页同步所有 AdGroup 数据
- **验证点**:
  - 分页同步
  - campaign_id 关联正确
  - 实时入库
  - Redis 进度跟踪
- **预期耗时**: 20-120 秒
- **数据量**: 通常是 Campaign 的 3-10 倍

---

### Test 4: 同步 Ad 数据
```python
test_04_sync_ads()
```
- **测试内容**: 分页同步所有 Ad 数据
- **验证点**:
  - 分页同步
  - adgroup_id 和 campaign_id 关联正确
  - image_ids 和 video_id 字段正确提取
  - 统计含素材的 Ad 数量
- **预期耗时**: 30-300 秒
- **数据量**: 通常最多（可能上万条）
- **额外统计**:
  - 含图片素材的 Ad 数量
  - 含视频素材的 Ad 数量

---

### Test 5: 同步素材数据
```python
test_05_sync_creatives()
```
- **测试内容**: 分页同步图片和视频素材（两阶段）
- **验证点**:
  - Image 阶段分页同步
  - Video 阶段分页同步
  - type 字段正确（'image' 或 'video'）
  - 断点续传支持（包含 stage 字段）
- **预期耗时**: 30-300 秒
- **数据量**: 取决于素材使用情况
- **日志示例**:
  ```
  [creatives] Starting image creatives sync
  [creatives][image] Total 500 items across 5 pages
  [creatives] Image creatives sync completed: 500 items
  [creatives] Starting video creatives sync
  [creatives][video] Total 300 items across 3 pages
  ```

---

### Test 6: 同步成效数据
```python
test_06_sync_hourly_performance()
```
- **测试内容**: 同步最近12小时的小时级成效数据
- **验证点**:
  - 时间范围正确（最近12小时）
  - 批量入库（每100条提交）
  - raw_data 包含完整指标
  - 关键指标完整：impressions, clicks, spend, ctr, conversion
- **预期耗时**: 20-180 秒
- **数据量**: 取决于活跃 Ad 数量（通常数千到数万条）
- **时间计算**:
  ```python
  end_time = datetime.now(timezone.utc)
  start_time = end_time - timedelta(hours=12)
  ```

---

### Test 7: 完整同步流程
```python
test_07_full_sync_pipeline()
```
- **测试内容**: 按顺序执行完整同步流程
- **同步步骤**:
  1. Advertiser 信息
  2. Campaigns
  3. AdGroups
  4. Ads
  5. Creatives
  6. Performance（最近12小时）
- **验证点**:
  - 所有步骤成功执行
  - 统计每个步骤的耗时
  - 统计总耗时
- **预期耗时**: 8-30 分钟（取决于数据量）
- **输出示例**:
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

### Test 8: 断点续传测试
```python
test_08_sync_with_resume()
```
- **测试内容**: 验证断点续传功能
- **测试流程**:
  1. 第一次完整同步（验证同步完成后进度被清除）
  2. 人工设置进度（模拟中断）
  3. 第二次同步（验证从断点继续）
- **验证点**:
  - Redis 进度正确保存
  - 同步完成后进度自动清除
  - 从断点处正确恢复
  - 进度信息完整（page, total_page, total_synced）
- **预期耗时**: 20-120 秒

---

### Test 9: Redis 连接测试
```python
test_09_redis_connection()
```
- **测试内容**: 验证 Redis 连接和基本操作
- **验证点**:
  - Redis ping 成功
  - 数据设置和获取正常
  - 过期时间设置正确
  - 连接参数正确（host, port, db）
- **预期耗时**: < 1 秒

---

## 🚀 使用方法

### 1. 运行所有测试
```bash
# 方法 1: 直接运行
python tests/test_data_sync.py

# 方法 2: 使用运行脚本
python tests/run_tests.py

# 方法 3: Windows 批处理
tests\run_tests.bat

# 方法 4: Linux/Mac Shell
bash tests/run_tests.sh
```

### 2. 运行单个测试
```bash
# 运行账号信息同步测试（最快）
python tests/run_tests.py test_01_sync_advertiser_info

# 运行 Campaign 同步测试
python tests/run_tests.py test_02_sync_campaigns

# 运行成效数据同步测试
python tests/run_tests.py test_06_sync_hourly_performance

# 运行完整流程测试（最慢）
python tests/run_tests.py test_07_full_sync_pipeline

# 运行 Redis 连接测试（最快）
python tests/run_tests.py test_09_redis_connection
```

### 3. 使用自定义账号
```bash
# 使用指定的 advertiser_id
python tests/run_tests.py --advertiser 7578838975251742737

# 运行指定测试并使用自定义账号
python tests/run_tests.py test_02_sync_campaigns --advertiser 7578838975251742737
```

### 4. 详细输出模式
```bash
python tests/run_tests.py --verbose
```

---

## 📊 测试报告

### 控制台输出
测试执行过程中会实时显示进度：
```
>>> Test 1: Sync Advertiser Info
✓ Advertiser synced successfully: Test Advertiser
  - Currency: USD
  - Timezone: America/Los_Angeles
  - Status: STATUS_ENABLE
  - raw_data keys: ['advertiser_id', 'advertiser_name', 'currency', ...]
================================================================================
Test: test_01_sync_advertiser_info
Duration: 2.35s
================================================================================
```

### JSON 报告文件
测试完成后生成 `tests/test_report.json`：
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
    // ... 更多测试结果
  ]
}
```

### 测试总结表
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
Total Time: 1181.50s (19.69 minutes)
Average Time: 131.28s
================================================================================
Test report saved to: tests/test_report.json
```

---

## 📈 性能统计

### 预期耗时（参考值）

基于默认测试账号 `7344928260997824514` 的预期数据量：

| 测试 | 预期数据量 | 预期耗时 | 说明 |
|------|------------|----------|------|
| Test 1 | 1 条 | 1-5s | 单条记录 |
| Test 2 | 100-1000 条 | 10-60s | 取决于 Campaign 数量 |
| Test 3 | 500-5000 条 | 20-120s | 通常是 Campaign 的 3-10 倍 |
| Test 4 | 1000-20000 条 | 30-300s | 数量最多 |
| Test 5 | 500-10000 条 | 30-300s | 图片+视频两阶段 |
| Test 6 | 1000-100000 条 | 20-180s | 12小时数据 |
| Test 7 | 全部 | 8-30分钟 | 完整流程 |
| Test 8 | 同 Test 2 | 20-120s | 两次同步 |
| Test 9 | N/A | < 1s | 连接测试 |

### 影响因素
- 网络速度
- TikTok API 响应速度
- 数据库性能
- Redis 性能
- 实际数据量

---

## 🔧 故障排查

### 1. 模块导入错误
**错误**: `ModuleNotFoundError: No module named 'src'`

**解决方案**:
```bash
# 确保从项目根目录运行
cd /g/work/ads_schedue_task
python tests/test_data_sync.py
```

### 2. Redis 连接失败
**错误**: `Redis connection failed`

**解决方案**:
```bash
# 检查 Redis 服务
redis-cli -h 10.0.0.216 -p 16379 -a kFXhMZHT8T ping

# 检查配置文件
cat conf/config.yaml | grep redis -A 5
```

### 3. 数据库连接失败
**解决方案**:
```bash
# 测试数据库连接
psql -h db.office.pg.domob-inc.cn -p 5433 -U socialbooster -d socialbooster -c "SELECT 1"
```

### 4. API 调用失败
**检查点**:
- Access token 是否有效
- Advertiser ID 是否正确
- API 权限是否完整

---

## 📚 相关文档

- [tests/README.md](README.md) - 完整测试文档
- [tests/QUICK_REFERENCE.md](QUICK_REFERENCE.md) - 快速参考
- [../SYNC_REFACTOR_COMPLETE.md](../SYNC_REFACTOR_COMPLETE.md) - 同步重构完成报告
- [../SYNC_UPGRADE_PROGRESS.md](../SYNC_UPGRADE_PROGRESS.md) - 同步升级文档

---

## ✅ 测试完成清单

- [x] 创建测试主文件（test_data_sync.py）
- [x] 创建测试运行脚本（run_tests.py）
- [x] 创建测试配置文件（test_config.py）
- [x] 编写 9 个完整测试用例
- [x] 添加执行耗时统计
- [x] 生成 JSON 格式测试报告
- [x] 创建完整测试文档（README.md）
- [x] 创建快速参考文档（QUICK_REFERENCE.md）
- [x] 创建批处理和 Shell 脚本
- [x] 设置默认测试账号（7344928260997824514）

---

**创建日期**: 2024-02-05
**默认测试账号**: 7344928260997824514
**测试文件位置**: `tests/` 目录
**测试报告输出**: `tests/test_report.json`
