# TikTok Ads 成效数据分析视图使用指南

## 📋 视图概述

**视图名称**: `v_tt_performance_analytics`

这是一个综合性的分析视图，整合了以下四张表的数据：
- `tt_hourly_performance` - 小时级成效数据（主表）
- `tt_adgroups` - 广告组信息
- `tt_campaigns` - 推广系列信息
- `tt_advertisers` - 广告主账户信息

## 🎯 字段分类

### 1. 基础标识字段
- `ad_id` - 广告 ID
- `stat_time_hour` - 统计时间（小时级）

### 2. 广告组字段（15个）
| 字段名 | 说明 |
|--------|------|
| adgroup_id | 广告组 ID |
| adgroup_name | 广告组名称 |
| shopping_ads_type | 购物广告类型 |
| adgroup_product_source | 广告组商品来源 |
| adgroup_budget_mode | 广告组广告预算类型 |
| adgroup_schedule_type | 广告投放时间类型 |
| adgroup_placements | 广告组投放版位 |
| adgroup_operation_status | 广告组操作状态 |
| adgroup_secondary_status | 广告组状态（二级状态）|
| adgroup_billing_event | 广告组计费事件 |
| adgroup_promotion_type | 广告组推广对象类型 |
| adgroup_optimization_goal | 广告组优化目标 |
| adgroup_create_time | 广告组创建时间 |
| adgroup_modify_time | 广告组修改时间 |
| promotion_type | 推广对象类型（从raw_data提取）|

### 3. 推广系列字段（11个）
| 字段名 | 说明 |
|--------|------|
| campaign_id | 推广系列 ID |
| campaign_name | 推广系列名称 |
| campaign_type | 推广系列类型 |
| campaign_budget_mode | 预算类型 |
| campaign_objective | 推广类型 |
| campaign_objective_type | 推广目标 |
| campaign_product_source | 推广系列商品来源 |
| campaign_operation_status | 操作状态 |
| campaign_secondary_status | 推广系列二级状态 |
| campaign_create_time | 推广系列创建时间 |
| campaign_modify_time | 推广系列修改时间 |

### 4. 账户字段（7个）
| 字段名 | 说明 |
|--------|------|
| account_id | 账户 ID（advertiser_id）|
| account_name | 账户名称 |
| country_code | 国家代码 |
| account_currency | 账户币种 |
| settlement_entity_id | 结算主体 ID |
| account_create_time | 广告账号创建时间 |
| account_approved_time | 广告账号下户时间 |

### 5. 基础成效指标（16个）
| 字段名 | 说明 |
|--------|------|
| spend | 消耗 |
| cash_spend | 现金消耗 |
| voucher_spend | 赠款消耗 |
| impressions | 展示 |
| clicks | 点击 |
| ctr | 点击率 |
| cpc | 平均点击成本 |
| cpm | 千次展示成本 |
| reach | 覆盖人数 |
| frequency | 频次 |
| cost_per_1000_reached | 覆盖千人成本 |
| gross_impressions | 总展示数（含无效）|
| currency | 货币 |
| result | 成效 |
| conversion | 转化 |
| conversion_rate | 转化率 |

### 6. 实时转化指标（5个）
| 字段名 | 说明 |
|--------|------|
| real_time_conversion | 实时转化量 |
| real_time_conversion_rate | 实时转化率 |
| cost_per_conversion | 平均转化成本 |
| real_time_cost_per_conversion | 实时平均转化成本 |
| real_time_result | 实时成效数 |

### 7. 季度时间计算字段（3个）
| 字段名 | 说明 | 计算逻辑 |
|--------|------|----------|
| quarterly_passed_day | 季度已过天数 | 从季度开始到统计日期 |
| quarterly_residue_day | 季度剩余天数 | 从统计日期到季度结束 |
| quarterly_day | 季度总天数 | 该季度的总天数（90/91/92天）|

### 8. 闭环标识（1个）
| 字段名 | 说明 | 判断逻辑 |
|--------|------|----------|
| is_close | 是否闭环 | 有任何转化数据则为"是"，否则为"否" |

### 9. 视频相关指标（5个）
| 字段名 | 说明 |
|--------|------|
| video_play_actions | 视频播放量 |
| video_watched_2s | 视频播放 2 秒次数 |
| video_watched_6s | 视频播放 6 秒次数 |
| engaged_view | 播放 6 秒次数（专注观看）|
| engaged_view_15s | 播放 15 秒次数（专注观看）|

### 10. 社交互动指标（6个）
| 字段名 | 说明 |
|--------|------|
| engagements | 点击数 |
| follows | 关注数 |
| likes | 点赞数 |
| comments | 评论数 |
| shares | 分享数 |
| profile_visits | 主页访问量 |

### 11. 创意互动指标（8个）
| 字段名 | 说明 |
|--------|------|
| clicks_on_music_disc | 音乐点击数 |
| duet_clicks | "合拍" 按钮点击数 |
| stitch_clicks | "拼接" 按钮点击数 |
| sound_usage_clicks | "使用音乐" 按钮点击数 |
| anchor_clicks | 锚点点击数 |
| clicks_on_hashtag_challenge | 话题点击数 |
| ix_video_views | 即时体验视频播放量 |
| tt_playlist_visit | 播放列表页面访问量 |

### 12. 直播相关指标（4个）
| 字段名 | 说明 |
|--------|------|
| live_views | 直播播放量 |
| live_unique_views | 直播去重播放量 |
| live_effective_views | 直播播放 10 秒次数 |
| live_product_clicks | 直播商品点击数 |

### 13. 应用安装和注册（5个）
| 字段名 | 说明 |
|--------|------|
| app_install | 应用安装 |
| real_time_app_install | 实时应用安装数 |
| registration | 去重注册次数 |
| total_registration | 注册次数 |
| tt_app_name | 推广应用名称 |

### 14. 应用电商行为（19个）
| 字段名 | 说明 |
|--------|------|
| purchase | 去重付费次数 |
| total_purchase | 付费次数 |
| complete_payment | 支付完成次数 |
| total_purchase_value | 付费价值 |
| app_event_add_to_cart | 去重加入购物车次数 |
| total_app_event_add_to_cart | 加入购物车次数 |
| total_app_event_add_to_cart_value | 加入购物车价值 |
| checkout | 去重结账次数 |
| total_checkout | 结账次数 |
| total_checkout_value | 结账价值 |
| view_content | 去重查看内容次数 |
| total_view_content | 查看内容次数 |
| total_view_content_value | 查看内容价值 |
| add_payment_info | 去重添加支付信息次数 |
| total_add_payment_info | 添加支付信息次数 |
| add_to_wishlist | 去重加入心愿单次数 |
| total_add_to_wishlist_value | 加入心愿单价值 |
| launch_app | 去重打开应用次数 |
| total_launch_app | 打开应用次数 |

### 15. 应用留存指标（2个）
| 字段名 | 说明 |
|--------|------|
| next_day_open | 次日留存 |
| total_next_day_open | 次日留存总数 |

### 16. 应用内广告指标（4个）
| 字段名 | 说明 |
|--------|------|
| in_app_ad_click | 去重应用内广告点击数 |
| total_in_app_ad_click | 应用内广告点击数 |
| in_app_ad_impr | 去重应用内广告展示数 |
| total_in_app_ad_impr | 应用内广告展示数 |

### 17. 其他字段（5个）
| 字段名 | 说明 |
|--------|------|
| smart_target | 优化目标（从raw_data提取）|
| aeo_type | 应用内事件优化类型 |
| mobile_app_id | 推广应用 ID |
| secondary_goal_result | 深层目标成效数 |
| total_landing_page_view | 落地页浏览总数 |

---

## 🚀 使用示例

### 1. 查看视图结构
```sql
\d+ v_tt_performance_analytics
```

### 2. 查询指定广告主的所有数据
```sql
SELECT *
FROM v_tt_performance_analytics
WHERE account_id = '7344928260997824514'
ORDER BY stat_time_hour DESC
LIMIT 100;
```

### 3. 查询指定日期范围的数据
```sql
SELECT *
FROM v_tt_performance_analytics
WHERE account_id = '7344928260997824514'
  AND stat_time_hour >= '2024-01-01 00:00:00'
  AND stat_time_hour < '2024-02-01 00:00:00'
ORDER BY stat_time_hour DESC;
```

### 4. 统计每个广告组的总消耗和点击
```sql
SELECT
    adgroup_id,
    adgroup_name,
    campaign_name,
    COUNT(*) as record_count,
    SUM(spend) as total_spend,
    SUM(clicks) as total_clicks,
    SUM(impressions) as total_impressions,
    AVG(ctr) as avg_ctr
FROM v_tt_performance_analytics
WHERE account_id = '7344928260997824514'
GROUP BY adgroup_id, adgroup_name, campaign_name
ORDER BY total_spend DESC;
```

### 5. 查询闭环转化数据（有实际转化的数据）
```sql
SELECT
    adgroup_id,
    adgroup_name,
    stat_time_hour,
    spend,
    conversion,
    conversion_rate,
    cost_per_conversion,
    is_close
FROM v_tt_performance_analytics
WHERE is_close = '是'
  AND account_id = '7344928260997824514'
ORDER BY conversion DESC;
```

### 6. 按季度分析消耗趋势
```sql
SELECT
    DATE_TRUNC('quarter', stat_time_hour::TIMESTAMP) as quarter,
    quarterly_day,
    COUNT(DISTINCT DATE(stat_time_hour::TIMESTAMP)) as days_with_data,
    SUM(spend) as total_spend,
    AVG(spend) as avg_hourly_spend,
    SUM(clicks) as total_clicks,
    SUM(conversion) as total_conversion
FROM v_tt_performance_analytics
WHERE account_id = '7344928260997824514'
GROUP BY DATE_TRUNC('quarter', stat_time_hour::TIMESTAMP), quarterly_day
ORDER BY quarter DESC;
```

### 7. 分析推广系列效果（Campaign级别）
```sql
SELECT
    campaign_id,
    campaign_name,
    campaign_objective_type,
    campaign_operation_status,
    COUNT(DISTINCT adgroup_id) as adgroup_count,
    SUM(spend) as total_spend,
    SUM(impressions) as total_impressions,
    SUM(clicks) as total_clicks,
    ROUND(AVG(ctr), 4) as avg_ctr,
    SUM(conversion) as total_conversion,
    CASE
        WHEN SUM(spend) > 0
        THEN ROUND(SUM(conversion) / SUM(spend), 4)
        ELSE 0
    END as roi_conversion_per_dollar
FROM v_tt_performance_analytics
WHERE account_id = '7344928260997824514'
GROUP BY campaign_id, campaign_name, campaign_objective_type, campaign_operation_status
ORDER BY total_spend DESC;
```

### 8. 查询应用推广数据
```sql
SELECT
    adgroup_id,
    adgroup_name,
    tt_app_name,
    mobile_app_id,
    aeo_type,
    SUM(app_install) as total_installs,
    SUM(real_time_app_install) as real_time_installs,
    SUM(spend) as total_spend,
    CASE
        WHEN SUM(app_install) > 0
        THEN ROUND(SUM(spend) / SUM(app_install), 2)
        ELSE 0
    END as cost_per_install
FROM v_tt_performance_analytics
WHERE tt_app_name IS NOT NULL
  AND tt_app_name != ''
GROUP BY adgroup_id, adgroup_name, tt_app_name, mobile_app_id, aeo_type
ORDER BY total_installs DESC;
```

### 9. 视频内容效果分析
```sql
SELECT
    adgroup_id,
    adgroup_name,
    SUM(video_play_actions) as total_plays,
    SUM(video_watched_2s) as watched_2s,
    SUM(video_watched_6s) as watched_6s,
    SUM(engaged_view_15s) as watched_15s,
    SUM(likes) as total_likes,
    SUM(shares) as total_shares,
    SUM(comments) as total_comments,
    CASE
        WHEN SUM(video_play_actions) > 0
        THEN ROUND(SUM(video_watched_6s)::NUMERIC / SUM(video_play_actions) * 100, 2)
        ELSE 0
    END as watch_6s_rate
FROM v_tt_performance_analytics
WHERE video_play_actions > 0
GROUP BY adgroup_id, adgroup_name
ORDER BY total_plays DESC;
```

### 10. 电商转化漏斗分析
```sql
SELECT
    adgroup_id,
    adgroup_name,
    SUM(impressions) as impressions,
    SUM(clicks) as clicks,
    SUM(total_landing_page_view) as landing_views,
    SUM(view_content) as content_views,
    SUM(app_event_add_to_cart) as add_to_cart,
    SUM(checkout) as checkouts,
    SUM(purchase) as purchases,
    SUM(total_purchase_value) as purchase_value,
    -- 转化率计算
    ROUND(SUM(clicks)::NUMERIC / NULLIF(SUM(impressions), 0) * 100, 2) as ctr_percent,
    ROUND(SUM(purchases)::NUMERIC / NULLIF(SUM(clicks), 0) * 100, 2) as purchase_rate
FROM v_tt_performance_analytics
WHERE account_id = '7344928260997824514'
GROUP BY adgroup_id, adgroup_name
HAVING SUM(impressions) > 0
ORDER BY purchase_value DESC;
```

---

## 📊 数据导出

### 导出为 CSV
```sql
COPY (
    SELECT * FROM v_tt_performance_analytics
    WHERE account_id = '7344928260997824514'
      AND stat_time_hour >= '2024-01-01'
      AND stat_time_hour < '2024-02-01'
) TO '/tmp/performance_data.csv' WITH CSV HEADER;
```

### 在 Python 中使用
```python
import pandas as pd
from sqlalchemy import create_engine

# 创建数据库连接
engine = create_engine('postgresql://user:password@localhost:5432/socialbooster')

# 读取视图数据
query = """
    SELECT *
    FROM v_tt_performance_analytics
    WHERE account_id = '7344928260997824514'
    AND stat_time_hour >= '2024-01-01'
    ORDER BY stat_time_hour DESC
"""

df = pd.read_sql(query, engine)
print(df.head())
```

---

## ⚙️ 创建视图

执行以下命令创建视图：

```bash
# 方法1: 使用 psql 命令行
psql -U postgres -d socialbooster -f sql/create_performance_view.sql

# 方法2: 在 psql 交互式命令行中
\i sql/create_performance_view.sql

# 方法3: 使用 Python
python -c "
from src.db.database import engine
with open('sql/create_performance_view.sql', 'r') as f:
    sql = f.read()
    with engine.connect() as conn:
        conn.execute(sql)
        conn.commit()
print('View created successfully!')
"
```

---

## 🔍 注意事项

### 1. 字段来源说明
- **直接字段**: 大部分字段来自表的直接列
- **JSONB 提取**: 部分字段从 `raw_data` JSONB 字段中提取（如 country_code, smart_target 等）
- **计算字段**: 季度相关字段和 is_close 字段是通过 SQL 函数计算得出

### 2. NULL 值处理
- 使用 `COALESCE` 函数为可能为 NULL 的数值字段提供默认值 0
- 字符串字段使用空字符串 `''` 作为默认值

### 3. 类型转换
- 所有 VARCHAR 和 TEXT 字段都转换为 TEXT 类型以保持一致性
- 时间字段格式化为 'YYYY-MM-DD HH24:MI:SS' 格式

### 4. 性能优化建议
- 查询时尽量添加 `account_id` 和 `stat_time_hour` 的过滤条件
- 对于大数据量查询，建议添加 `LIMIT` 限制
- 考虑为常用查询条件创建物化视图

### 5. 闭环判断逻辑
视图中的 `is_close` 字段通过以下条件判断：
```sql
CASE
    WHEN COALESCE(conversion, 0) > 0
         OR COALESCE(real_time_conversion, 0) > 0
         OR COALESCE(complete_payment, 0) > 0
         OR COALESCE(purchase, 0) > 0
    THEN '是'
    ELSE '否'
END
```

---

## 🛠️ 维护和更新

### 刷新视图（如果改为物化视图）
如果将来需要更高性能，可以改为物化视图：

```sql
-- 删除普通视图
DROP VIEW IF EXISTS v_tt_performance_analytics;

-- 创建物化视图
CREATE MATERIALIZED VIEW v_tt_performance_analytics AS
-- ... （相同的 SELECT 语句）

-- 创建索引
CREATE INDEX idx_perf_view_account ON v_tt_performance_analytics(account_id);
CREATE INDEX idx_perf_view_time ON v_tt_performance_analytics(stat_time_hour);
CREATE INDEX idx_perf_view_adgroup ON v_tt_performance_analytics(adgroup_id);

-- 刷新物化视图数据
REFRESH MATERIALIZED VIEW v_tt_performance_analytics;
```

---

## 📈 字段统计

| 分类 | 字段数 |
|------|--------|
| 基础标识 | 2 |
| 广告组字段 | 15 |
| 推广系列字段 | 11 |
| 账户字段 | 7 |
| 基础成效指标 | 16 |
| 实时转化指标 | 5 |
| 季度时间字段 | 3 |
| 闭环标识 | 1 |
| 视频指标 | 5 |
| 社交互动 | 6 |
| 创意互动 | 8 |
| 直播相关 | 4 |
| 应用安装注册 | 5 |
| 应用电商行为 | 19 |
| 应用留存 | 2 |
| 应用内广告 | 4 |
| 其他字段 | 5 |
| **总计** | **118** |

---

**创建日期**: 2026-02-16
**视图版本**: 1.0
**状态**: ✅ 可用
