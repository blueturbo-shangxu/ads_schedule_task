-- ============================================================
-- TikTok Ads 综合成效数据视图
-- 创建日期: 2026-02-16
-- 说明: 联合广告组、推广系列、广告主和成效数据，提供完整的数据分析视图
-- ============================================================

CREATE OR REPLACE VIEW v_tt_performance_analytics AS
SELECT
    -- ========== 基础标识字段 ==========
    perf.ad_id::TEXT AS ad_id,
    TO_CHAR(perf.stat_time_hour, 'YYYY-MM-DD HH24:MI:SS') AS stat_time_hour,

    -- ========== 广告组字段 ==========
    ag.adgroup_id::TEXT AS adgroup_id,
    ag.adgroup_name::TEXT AS adgroup_name,
    ag.shopping_ads_type::TEXT AS shopping_ads_type,
    ag.adgroup_product_source::TEXT AS adgroup_product_source,
    ag.adgroup_budget_mode::TEXT AS adgroup_budget_mode,
    ag.adgroup_schedule_type::TEXT AS adgroup_schedule_type,
    ag.adgroup_placements::TEXT AS adgroup_placements,
    ag.adgroup_operation_status::TEXT AS adgroup_operation_status,
    ag.adgroup_secondary_status::TEXT AS adgroup_secondary_status,
    ag.adgroup_billing_event::TEXT AS adgroup_billing_event,
    ag.adgroup_promotion_type::TEXT AS adgroup_promotion_type,
    ag.adgroup_optimization_goal::TEXT AS adgroup_optimization_goal,
    TO_CHAR(ag.adgroup_create_time, 'YYYY-MM-DD HH24:MI:SS') AS adgroup_create_time,
    TO_CHAR(ag.adgroup_modify_time, 'YYYY-MM-DD HH24:MI:SS') AS adgroup_modify_time,

    -- ========== 推广系列字段 ==========
    c.campaign_id::TEXT AS campaign_id,
    c.campaign_name::TEXT AS campaign_name,
    c.campaign_type::TEXT AS campaign_type,
    c.campaign_budget_mode::TEXT AS campaign_budget_mode,
    c.campaign_objective::TEXT AS campaign_objective,
    c.campaign_objective_type::TEXT AS campaign_objective_type,
    c.campaign_product_source::TEXT AS campaign_product_source,
    c.campaign_operation_status::TEXT AS campaign_operation_status,
    c.campaign_secondary_status::TEXT AS campaign_secondary_status,
    TO_CHAR(c.campaign_create_time, 'YYYY-MM-DD HH24:MI:SS') AS campaign_create_time,
    TO_CHAR(c.campaign_modify_time, 'YYYY-MM-DD HH24:MI:SS') AS campaign_modify_time,

    -- ========== 账户字段 ==========
    adv.advertiser_id::TEXT AS account_id,
    adv.advertiser_name::TEXT AS account_name,
    COALESCE(adv.raw_data->>'country_code', '')::TEXT AS country_code,
    adv.currency::TEXT AS account_currency,
    adv.settlement_entity_id::TEXT AS settlement_entity_id,
    TO_CHAR(adv.account_create_time, 'YYYY-MM-DD HH24:MI:SS') AS account_create_time,
    TO_CHAR(adv.account_approved_time, 'YYYY-MM-DD HH24:MI:SS') AS account_approved_time,

    -- ========== 基础成效指标 ==========
    perf.spend,
    perf.cash_spend,

    -- ========== 季度相关计算字段 ==========
    -- 季度已过天数（从季度开始到统计日期）
    (perf.stat_time_hour::DATE - DATE_TRUNC('quarter', perf.stat_time_hour)::DATE + 1)::TEXT AS quarterly_passed_day,
    -- 季度剩余天数（从统计日期到季度结束）
    ((DATE_TRUNC('quarter', perf.stat_time_hour) + INTERVAL '3 months')::DATE - perf.stat_time_hour::DATE)::TEXT AS quarterly_residue_day,
    -- 季度总天数
    ((DATE_TRUNC('quarter', perf.stat_time_hour) + INTERVAL '3 months')::DATE - DATE_TRUNC('quarter', perf.stat_time_hour)::DATE)::TEXT AS quarterly_day,

    -- ========== 闭环标识 ==========
    -- 如果有转化数据则认为是闭环
    CASE
        WHEN COALESCE(perf.conversion, 0) > 0
             OR COALESCE(perf.real_time_conversion, 0) > 0
             OR COALESCE(perf.complete_payment, 0) > 0
             OR COALESCE(perf.purchase, 0) > 0
        THEN '是'
        ELSE '否'
    END::TEXT AS is_close,

    -- ========== 展示和点击指标 ==========
    perf.impressions,
    perf.clicks,
    perf.conversion,
    perf.result,
    perf.frequency,
    perf.currency,
    perf.ctr,
    perf.cost_per_1000_reached,
    perf.reach,
    perf.video_play_actions,
    perf.cpc,
    perf.cpm,

    -- ========== 转化指标 ==========
    perf.real_time_conversion,
    perf.conversion_rate,
    perf.cost_per_conversion,
    perf.real_time_cost_per_conversion,
    perf.real_time_conversion_rate,

    -- ========== 电商指标 ==========
    perf.app_install,
    perf.voucher_spend,
    perf.complete_payment,
    perf.total_purchase_value,

    -- ========== 从 raw_data 提取的字段 ==========
    COALESCE(ag.raw_data->>'promotion_type', ag.adgroup_promotion_type)::TEXT AS promotion_type,
    COALESCE(ag.raw_data->>'smart_target', '')::TEXT AS smart_target,
    COALESCE(ag.raw_data->>'aeo_type', '')::TEXT AS aeo_type,
    COALESCE(ag.raw_data->>'tt_app_name', '')::TEXT AS tt_app_name,
    COALESCE(ag.raw_data->>'mobile_app_id', '')::TEXT AS mobile_app_id,

    -- ========== 深层转化指标 ==========
    perf.real_time_result,
    perf.secondary_goal_result,

    -- ========== 视频互动指标 ==========
    perf.video_watched_2s,
    perf.video_watched_6s,
    perf.engaged_view,
    perf.engaged_view_15s,

    -- ========== 社交互动指标 ==========
    perf.engagements,
    perf.follows,
    perf.likes,
    perf.comments,
    perf.shares,
    perf.profile_visits,

    -- ========== 创意互动指标 ==========
    COALESCE(perf.raw_data->'metrics'->>'clicks_on_music_disc', '0')::DECIMAL(32,10) AS clicks_on_music_disc,
    COALESCE(perf.raw_data->'metrics'->>'duet_clicks', '0')::DECIMAL(32,10) AS duet_clicks,
    COALESCE(perf.raw_data->'metrics'->>'stitch_clicks', '0')::DECIMAL(32,10) AS stitch_clicks,
    COALESCE(perf.raw_data->'metrics'->>'sound_usage_clicks', '0')::DECIMAL(32,10) AS sound_usage_clicks,
    perf.anchor_clicks,
    COALESCE(perf.raw_data->'metrics'->>'clicks_on_hashtag_challenge', '0')::DECIMAL(32,10) AS clicks_on_hashtag_challenge,
    COALESCE(perf.raw_data->'metrics'->>'ix_video_views', '0')::DECIMAL(32,10) AS ix_video_views,
    COALESCE(perf.raw_data->'metrics'->>'tt_playlist_visit', '0')::DECIMAL(32,10) AS tt_playlist_visit,

    -- ========== 直播相关指标 ==========
    COALESCE(perf.raw_data->'metrics'->>'live_views', '0')::DECIMAL(32,10) AS live_views,
    COALESCE(perf.raw_data->'metrics'->>'live_unique_views', '0')::DECIMAL(32,10) AS live_unique_views,
    COALESCE(perf.raw_data->'metrics'->>'live_effective_views', '0')::DECIMAL(32,10) AS live_effective_views,
    COALESCE(perf.raw_data->'metrics'->>'live_product_clicks', '0')::DECIMAL(32,10) AS live_product_clicks,

    -- ========== 应用相关指标 ==========
    perf.real_time_app_install,
    perf.registration,
    perf.total_registration,
    perf.purchase,
    perf.total_purchase,

    -- ========== 应用电商行为指标 ==========
    perf.app_event_add_to_cart,
    perf.total_app_event_add_to_cart,
    perf.total_app_event_add_to_cart_value,
    perf.checkout,
    perf.total_checkout,
    perf.total_checkout_value,
    perf.view_content,
    perf.total_view_content,
    perf.total_view_content_value,

    -- ========== 留存指标 ==========
    COALESCE(perf.raw_data->'metrics'->>'next_day_open', '0')::DECIMAL(32,10) AS next_day_open,
    COALESCE(perf.raw_data->'metrics'->>'total_next_day_open', '0')::DECIMAL(32,10) AS total_next_day_open,

    -- ========== 其他应用行为指标 ==========
    COALESCE(perf.raw_data->'metrics'->>'add_payment_info', '0')::DECIMAL(32,10) AS add_payment_info,
    COALESCE(perf.raw_data->'metrics'->>'total_add_payment_info', '0')::DECIMAL(32,10) AS total_add_payment_info,
    COALESCE(perf.raw_data->'metrics'->>'add_to_wishlist', '0')::DECIMAL(32,10) AS add_to_wishlist,
    COALESCE(perf.raw_data->'metrics'->>'total_add_to_wishlist_value', '0')::DECIMAL(32,10) AS total_add_to_wishlist_value,
    COALESCE(perf.raw_data->'metrics'->>'launch_app', '0')::DECIMAL(32,10) AS launch_app,
    COALESCE(perf.raw_data->'metrics'->>'total_launch_app', '0')::DECIMAL(32,10) AS total_launch_app,

    -- ========== 应用内广告指标 ==========
    COALESCE(perf.raw_data->'metrics'->>'in_app_ad_click', '0')::DECIMAL(32,10) AS in_app_ad_click,
    COALESCE(perf.raw_data->'metrics'->>'total_in_app_ad_click', '0')::DECIMAL(32,10) AS total_in_app_ad_click,
    COALESCE(perf.raw_data->'metrics'->>'in_app_ad_impr', '0')::DECIMAL(32,10) AS in_app_ad_impr,
    COALESCE(perf.raw_data->'metrics'->>'total_in_app_ad_impr', '0')::DECIMAL(32,10) AS total_in_app_ad_impr,

    -- ========== 其他展示和落地页指标 ==========
    perf.gross_impressions,
    perf.total_landing_page_view

FROM
    tt_hourly_performance perf
    -- 先通过 ad_id 关联到 tt_ads 表获取 adgroup_id 和 campaign_id
    LEFT JOIN tt_ads ad ON perf.ad_id = ad.ad_id
    -- 再通过 adgroup_id 关联到 tt_adgroups 表
    LEFT JOIN tt_adgroups ag ON ad.adgroup_id = ag.adgroup_id
    -- 通过 campaign_id 关联到 tt_campaigns 表
    LEFT JOIN tt_campaigns c ON ad.campaign_id = c.campaign_id
    -- 通过 advertiser_id 关联到 tt_advertisers 表
    LEFT JOIN tt_advertisers adv ON perf.advertiser_id = adv.advertiser_id;

-- ============================================================
-- 为视图添加注释
-- ============================================================
COMMENT ON VIEW v_tt_performance_analytics IS 'TikTok Ads 综合成效数据分析视图 - 包含广告组、推广系列、账户和完整成效指标

关联逻辑:
1. tt_hourly_performance.ad_id -> tt_ads.ad_id (获取 adgroup_id 和 campaign_id)
2. tt_ads.adgroup_id -> tt_adgroups.adgroup_id
3. tt_ads.campaign_id -> tt_campaigns.campaign_id
4. tt_hourly_performance.advertiser_id -> tt_advertisers.advertiser_id';

-- ============================================================
-- 使用示例
-- ============================================================
-- 1. 查询指定广告主的成效数据
-- SELECT * FROM v_tt_performance_analytics WHERE account_id = '7344928260997824514';

-- 2. 查询指定日期范围的数据
-- SELECT * FROM v_tt_performance_analytics
-- WHERE account_id = '7344928260997824514'
--   AND stat_time_hour >= '2024-01-01 00:00:00'
--   AND stat_time_hour < '2024-02-01 00:00:00';

-- 3. 统计每个广告组的总消耗
-- SELECT adgroup_id, adgroup_name, SUM(spend) as total_spend
-- FROM v_tt_performance_analytics
-- WHERE adgroup_id IS NOT NULL
-- GROUP BY adgroup_id, adgroup_name
-- ORDER BY total_spend DESC;

-- 4. 查询闭环转化数据
-- SELECT * FROM v_tt_performance_analytics WHERE is_close = '是';
