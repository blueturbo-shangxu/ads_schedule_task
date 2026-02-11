# 测试用例快速参考

## 测试用例列表

| # | 测试名称 | 测试内容 | 预期耗时 | 验证点 |
|---|----------|----------|----------|--------|
| 1 | test_01_sync_advertiser_info | 同步广告账号信息 | 1-5s | 账号信息完整、raw_data 保存 |
| 2 | test_02_sync_campaigns | 同步 Campaign 数据 | 10-60s | 分页同步、进度显示、Redis 跟踪 |
| 3 | test_03_sync_adgroups | 同步 AdGroup 数据 | 20-120s | 关联正确、实时入库 |
| 4 | test_04_sync_ads | 同步 Ad 数据 | 30-300s | 素材ID提取、关联完整 |
| 5 | test_05_sync_creatives | 同步素材数据 | 30-300s | 两阶段同步、type 字段 |
| 6 | test_06_sync_hourly_performance | 同步成效数据（12小时） | 20-180s | 时间范围、批量入库 |
| 7 | test_07_full_sync_pipeline | 完整同步流程 | 8-30分钟 | 所有步骤成功、总耗时 |
| 8 | test_08_sync_with_resume | 断点续传测试 | 20-120s | Redis 进度、恢复功能 |
| 9 | test_09_redis_connection | Redis 连接测试 | < 1s | Ping、存取数据 |

## 快速运行命令

### 运行所有测试
```bash
python tests/test_data_sync.py
```

### 运行单个测试
```bash
# 测试账号信息同步（最快）
python tests/run_tests.py test_01_sync_advertiser_info

# 测试 Campaign 同步
python tests/run_tests.py test_02_sync_campaigns

# 测试成效数据同步
python tests/run_tests.py test_06_sync_hourly_performance

# 测试 Redis 连接（最快）
python tests/run_tests.py test_09_redis_connection
```

### 使用不同账号
```bash
python tests/run_tests.py --advertiser 7578838975251742737
```

## 测试顺序建议

### 首次测试（推荐顺序）
1. `test_09_redis_connection` - 验证环境
2. `test_01_sync_advertiser_info` - 基础数据
3. `test_02_sync_campaigns` - 第一级数据
4. `test_03_sync_adgroups` - 第二级数据
5. `test_04_sync_ads` - 第三级数据
6. `test_05_sync_creatives` - 素材数据
7. `test_06_sync_hourly_performance` - 成效数据

### 快速验证（3个核心测试）
1. `test_09_redis_connection` - 环境检查
2. `test_02_sync_campaigns` - 核心同步功能
3. `test_06_sync_hourly_performance` - 成效数据

### 完整验证
运行 `test_07_full_sync_pipeline` - 一次性测试所有功能

## 测试账号

**默认测试账号**: `7344928260997824514`

可以使用 `--advertiser` 参数指定其他账号。

## 测试报告位置

- **JSON 报告**: `tests/test_report.json`
- **控制台输出**: 实时显示
- **日志文件**: `logs/app.log`

## 预期结果

所有测试都应该 **PASS**，如果有 **FAIL**：
1. 检查日志文件 `logs/app.log`
2. 查看 `tests/test_report.json` 中的错误信息
3. 验证配置文件 `conf/config.yaml`
4. 检查网络和服务连接

## 性能基准

| 数据类型 | 1000条数据 | 10000条数据 | 50000条数据 |
|----------|------------|-------------|-------------|
| Campaigns | ~30s | ~5min | ~25min |
| AdGroups | ~1min | ~10min | ~50min |
| Ads | ~2min | ~20min | ~100min |
| Creatives | ~3min | ~30min | ~150min |
| Performance | ~30s | ~3min | ~15min |

**注意**: 以上为参考值，实际耗时受网络和服务器性能影响。
