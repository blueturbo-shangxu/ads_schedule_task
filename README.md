# TikTok Ads Data Sync System

一个用于同步 TikTok Ads 广告数据的完整系统，支持 OAuth 授权、多层级广告数据同步、素材管理和投放效果数据采集。

## 📋 目录

- [功能特性](#功能特性)
- [项目结构](#项目结构)
- [快速开始](#快速开始)
- [核心功能](#核心功能)
- [API 文档](#api-文档)
- [数据库设计](#数据库设计)
- [技术栈](#技术栈)

---

## 🚀 功能特性

### 核心功能

1. **OAuth 授权管理**
   - TikTok 账号 OAuth 2.0 授权
   - 自动获取用户信息（user_id, display_name, email）
   - user_id 唯一约束，支持 token 更新（upsert）
   - 自动同步授权的广告账户列表

2. **多层级广告数据同步**
   - **Advertiser (广告主)**: 账户信息、货币、时区、状态
   - **Campaign (广告系列)**: 预算、投放目标、状态
   - **AdGroup (广告组)**: 定向、出价、预算
   - **Ad (广告)**: 广告文案、落地页、创意素材、广告格式（SINGLE_IMAGE, SINGLE_VIDEO, CAROUSEL_ADS 等）

3. **素材管理**
   - 图片素材同步（支持 SINGLE_IMAGE 格式）
   - 视频素材同步（支持 SINGLE_VIDEO 格式）
   - 基于 ad_format 字段的智能过滤
   - 迭代器模式节省内存

4. **投放数据采集**
   - 小时级别投放数据（展示、点击、转化等）
   - 支持自定义时间范围查询（最多 12 小时）
   - 数据汇总和分析接口

5. **高性能同步机制**
   - **实时入库**: 每页数据立即提交，避免内存溢出
   - **Redis 进度追踪**: 支持断点续传和进度查询
   - **重试机制**: API 调用和数据库操作自动重试（指数退避）
   - **详细日志**: 分页进度、耗时统计、百分比进度
   - **异步任务**: Celery 后台处理大数据量同步

6. **数据完整性**
   - 原始数据保存（raw_data 字段）
   - 时间戳自动管理（created_at, updated_at）
   - Upsert 机制避免重复数据

---

## 📁 项目结构

```
ads_schedue_task/
├── conf/                          # 配置文件
│   └── config.yaml                # 主配置（API 凭证、数据库、Redis）
├── sql/                           # 数据库脚本
│   ├── init_tables.sql            # 初始化表结构
│   ├── add_user_fields_to_auth_tokens.sql   # 用户信息字段迁移
│   ├── add_ad_format_to_ads.sql   # ad_format 字段迁移
│   └── remove_fk_add_raw_data.sql # 移除外键、添加 raw_data
├── src/                           # 源代码
│   ├── api/                       # FastAPI 路由
│   │   ├── auth.py                # 授权接口
│   │   ├── sync.py                # 数据同步接口
│   │   ├── performance.py         # 投放数据接口
│   │   └── tasks.py               # 任务状态查询
│   ├── models/                    # 数据模型
│   │   ├── database.py            # 数据库连接配置
│   │   └── models.py              # SQLAlchemy ORM 模型
│   ├── services/                  # 业务服务层
│   │   ├── tiktok_client.py       # TikTok API 客户端
│   │   ├── auth_service.py        # 授权服务
│   │   ├── data_sync_service.py   # 数据同步服务（核心）
│   │   └── performance_service.py # 投放数据服务
│   ├── tasks/                     # Celery 异步任务
│   │   ├── celery_app.py          # Celery 配置
│   │   └── sync_tasks.py          # 同步任务定义
│   ├── utils/                     # 工具模块
│   │   ├── config.py              # 配置加载
│   │   ├── logger.py              # 日志配置
│   │   ├── redis_client.py        # Redis 客户端
│   │   └── database.py            # 数据库工具
│   └── app.py                     # FastAPI 应用实例
├── tests/                         # 测试文件
├── logs/                          # 日志目录
├── main.py                        # 程序入口
├── requirements.txt               # Python 依赖
└── README.md                      # 项目文档
```

---

## 🏁 快速开始

### 1. 环境准备

**依赖要求**:
- Python 3.8+
- PostgreSQL 12+
- Redis 5+

**安装依赖**:
```bash
pip install -r requirements.txt
```

### 2. 配置

编辑 `conf/config.yaml`:

```yaml
tiktok:
  app_id: "your_app_id"
  secret: "your_secret"
  redirect_uri: "http://localhost:8000/auth/callback"
  api_version: "v1.3"
  base_url: "https://business-api.tiktok.com/open_api/v1.3/"

database:
  host: "localhost"
  port: 5432
  username: "postgres"
  password: "your_password"
  database: "tiktok_ads"

redis:
  host: "localhost"
  port: 6379
  db: 0

server:
  host: "0.0.0.0"
  port: 8000
```

### 3. 数据库初始化

```bash
# 创建数据库
createdb tiktok_ads

# 初始化表结构
psql -h localhost -U postgres -d tiktok_ads -f sql/init_tables.sql

# 执行迁移（按顺序）
psql -h localhost -U postgres -d tiktok_ads -f sql/remove_fk_add_raw_data.sql
psql -h localhost -U postgres -d tiktok_ads -f sql/add_user_fields_to_auth_tokens.sql
psql -h localhost -U postgres -d tiktok_ads -f sql/add_ad_format_to_ads.sql
```

### 4. 启动服务

**启动 Web 服务器**:
```bash
python main.py
```

服务器启动在 `http://localhost:8000`

**启动 Celery Worker** (另一个终端):
```bash
python main.py --celery
```

### 5. 授权流程

1. 访问 `http://localhost:8000/auth/`
2. 点击"TikTok 授权登录"
3. 完成 TikTok 账号授权
4. 系统自动获取用户信息和授权的广告账户

---

## 🔧 核心功能

### 1. OAuth 授权

**接口**:
- `GET /auth/` - 授权入口页面
- `GET /auth/login` - 跳转到 TikTok OAuth
- `GET /auth/callback` - OAuth 回调处理

**工作流程**:
```
用户点击授权 → TikTok OAuth → 获取 auth_code
→ 交换 access_token → 调用 /user/info/
→ 保存用户信息（user_id 唯一） → 获取 advertiser_ids
→ 同步广告账户信息 → 完成
```

### 2. 数据同步

#### 同步广告主信息

```bash
# 通过 API
curl -X POST "http://localhost:8000/sync/advertiser" \
  -H "Content-Type: application/json" \
  -d '{"advertiser_id": "7344928260997824514"}'
```

```python
# 通过代码
from src.services.data_sync_service import DataSyncService
from src.utils.database import SessionLocal

db = SessionLocal()
sync_service = DataSyncService(db, access_token='your_token')

# 同步完整广告数据
result = sync_service.sync_all_for_advertiser('7344928260997824514')
```

**日志示例**:
```
[campaigns] Starting sync for advertiser 7344928260997824514
[campaigns] Page 1/1 completed: 1/1 items synced, 2.15s elapsed | Progress: 100.0%
[creatives] Found 450 image IDs (SINGLE_IMAGE) and 120 video IDs (SINGLE_VIDEO)
[creatives][image] Batch 1/9 completed: 50 items synced, 5.23s elapsed | Progress: 11.1%
[creatives] Sync completed: 570/570 total synced (100.0% success rate)
```

### 3. 投放数据采集

```bash
# 异步拉取（推荐）
curl -X POST "http://localhost:8000/performance/sync" \
  -H "Content-Type: application/json" \
  -d '{
    "advertiser_id": "7344928260997824514",
    "start_datetime": "2024-01-01 00:00:00",
    "end_datetime": "2024-01-01 12:00:00"
  }'

# 查询任务状态
curl "http://localhost:8000/tasks/{task_id}"
```

---

## 📚 API 文档

### 主要接口

| 模块 | 接口 | 方法 | 说明 |
|------|------|------|------|
| 授权 | `/auth/` | GET | 授权入口 |
| 授权 | `/auth/callback` | GET | OAuth 回调 |
| 同步 | `/sync/advertiser` | POST | 完整同步（异步） |
| 同步 | `/sync/campaigns/{id}` | GET | 同步 campaigns |
| 同步 | `/sync/ads/{id}` | GET | 同步 ads |
| 同步 | `/sync/creatives/{id}` | GET | 同步素材 |
| 投放 | `/performance/sync` | POST | 同步投放数据 |
| 任务 | `/tasks/{task_id}` | GET | 查询任务状态 |

**交互式文档**:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

---

## 🗄️ 数据库设计

### 核心表

1. **tt_auth_tokens**: OAuth 授权信息、用户信息
2. **tt_advertisers**: 广告主账户信息
3. **tt_campaigns**: 广告系列
4. **tt_adgroups**: 广告组
5. **tt_ads**: 广告（含 ad_format 字段）
6. **tt_creatives**: 素材（图片/视频）
7. **tt_hourly_performance**: 小时投放数据

### 关键字段

**tt_auth_tokens**:
- `user_id` (UNIQUE): TikTok 用户 ID
- `advertiser_ids` (JSONB): 授权的广告账户列表

**tt_ads**:
- `ad_format`: 广告格式（SINGLE_IMAGE, SINGLE_VIDEO, CAROUSEL_ADS, CATALOG_CAROUSEL, LIVE_CONTENT）
- `image_ids` (JSONB): 图片 ID 列表
- `video_id`: 视频 ID

**所有表都有**:
- `raw_data` (JSONB): 原始 API 数据
- `created_at`, `updated_at`: 时间戳

---

## 🛠️ 技术栈

- **Web 框架**: FastAPI
- **ORM**: SQLAlchemy
- **数据库**: PostgreSQL
- **缓存/队列**: Redis
- **异步任务**: Celery
- **API**: TikTok Marketing API v1.3
- **语言**: Python 3.8+

---

## 📊 性能优化

1. **内存优化**
   - 迭代器模式（`yield`）
   - 分页立即入库
   - 数据库聚合查询

2. **查询优化**
   - 关键字段索引
   - JSONB 函数优化
   - ad_format 过滤

3. **并发控制**
   - Celery 异步任务
   - 重试机制（指数退避）
   - Redis 断点续传

---

## ⚠️ 注意事项

1. **API 速率限制**: 沙盒 QPS=1，生产环境需调整
2. **时间范围限制**: 投放数据查询最多 12 小时
3. **Redis 依赖**: 确保 Redis 服务运行
4. **数据库迁移**: 按顺序执行 SQL 脚本

---

## 📝 开发与调试

```bash
# 查看日志
tail -f logs/app.log

# 清空 Redis 进度
redis-cli KEYS "sync:progress:*" | xargs redis-cli DEL

# 数据库统计
psql -d tiktok_ads -c "SELECT COUNT(*) FROM tt_ads;"
```

---

## 📄 License

MIT License

---

**最后更新**: 2026-02-06  
**版本**: 2.0.0  
**状态**: ✅ 生产就绪
