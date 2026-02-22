-- ============================================================
-- TikTok Ads 数据管理系统 - 完整数据库初始化脚本
-- 数据库: PostgreSQL
-- 创建日期: 2026-02-15
-- 说明: 整合所有SQL迁移脚本，一次性创建完整的数据库结构
-- ============================================================

-- ============================================================
-- 1. 授权信息表 (tt_auth_tokens)
-- ============================================================
CREATE TABLE IF NOT EXISTS tt_auth_tokens (
    id SERIAL PRIMARY KEY,
    app_id VARCHAR(100) NOT NULL,
    access_token TEXT NOT NULL,
    refresh_token TEXT,
    advertiser_ids JSONB,
    scope JSONB,
    expires_at TIMESTAMP,

    -- 用户信息字段
    user_id VARCHAR(100),
    display_name VARCHAR(200),
    email VARCHAR(200),
    user_create_time TIMESTAMP,
    user_avatar_url TEXT,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE
);

COMMENT ON TABLE tt_auth_tokens IS 'TikTok 授权令牌表';
COMMENT ON COLUMN tt_auth_tokens.app_id IS '应用ID';
COMMENT ON COLUMN tt_auth_tokens.access_token IS '访问令牌';
COMMENT ON COLUMN tt_auth_tokens.refresh_token IS '刷新令牌';
COMMENT ON COLUMN tt_auth_tokens.advertiser_ids IS '绑定的广告主ID列表';
COMMENT ON COLUMN tt_auth_tokens.scope IS '授权范围';
COMMENT ON COLUMN tt_auth_tokens.expires_at IS '过期时间';
COMMENT ON COLUMN tt_auth_tokens.user_id IS '用户ID（唯一）';
COMMENT ON COLUMN tt_auth_tokens.display_name IS '用户显示名称';
COMMENT ON COLUMN tt_auth_tokens.email IS '用户邮箱';
COMMENT ON COLUMN tt_auth_tokens.user_create_time IS '用户创建时间';
COMMENT ON COLUMN tt_auth_tokens.user_avatar_url IS '用户头像URL';
COMMENT ON COLUMN tt_auth_tokens.created_at IS '创建时间';
COMMENT ON COLUMN tt_auth_tokens.updated_at IS '更新时间';
COMMENT ON COLUMN tt_auth_tokens.is_active IS '是否有效';

-- ============================================================
-- 2. 广告主信息表 (tt_advertisers)
-- ============================================================
CREATE TABLE IF NOT EXISTS tt_advertisers (
    id SERIAL PRIMARY KEY,
    advertiser_id VARCHAR(100) UNIQUE NOT NULL,
    advertiser_name VARCHAR(200),
    currency VARCHAR(10),
    timezone VARCHAR(50),
    status VARCHAR(50),
    account_create_time TIMESTAMP,
    account_approved_time TIMESTAMP,
    settlement_entity_id VARCHAR(100),

    -- 同步控制字段
    sync_enabled BOOLEAN NOT NULL DEFAULT FALSE,

    -- 原始数据字段
    raw_data JSONB,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE tt_advertisers IS 'TikTok 广告主信息表';
COMMENT ON COLUMN tt_advertisers.advertiser_id IS '广告主ID';
COMMENT ON COLUMN tt_advertisers.advertiser_name IS '广告主名称';
COMMENT ON COLUMN tt_advertisers.currency IS '货币';
COMMENT ON COLUMN tt_advertisers.timezone IS '时区';
COMMENT ON COLUMN tt_advertisers.status IS '状态';
COMMENT ON COLUMN tt_advertisers.sync_enabled IS '是否启用同步（手动标记）';
COMMENT ON COLUMN tt_advertisers.raw_data IS 'API原始返回数据(完整JSON)';

-- ============================================================
-- 3. Campaign（推广系列）表 (tt_campaigns)
-- ============================================================
CREATE TABLE IF NOT EXISTS tt_campaigns (
    id SERIAL PRIMARY KEY,
    campaign_id VARCHAR(100) UNIQUE NOT NULL,
    campaign_name VARCHAR(500),
    advertiser_id VARCHAR(100) NOT NULL,
    campaign_type VARCHAR(50),
    campaign_budget_mode VARCHAR(50),
    campaign_objective VARCHAR(50),
    campaign_objective_type VARCHAR(50),
    campaign_product_source VARCHAR(50),
    campaign_operation_status VARCHAR(50),
    campaign_secondary_status VARCHAR(50),
    campaign_create_time TIMESTAMP,
    campaign_modify_time TIMESTAMP,
    budget DECIMAL(20,2),

    -- 原始数据字段
    raw_data JSONB,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE tt_campaigns IS 'TikTok Campaign 表';
COMMENT ON COLUMN tt_campaigns.raw_data IS 'API原始返回数据(完整JSON)';

-- ============================================================
-- 4. Ad Group（广告组）表 (tt_adgroups)
-- ============================================================
CREATE TABLE IF NOT EXISTS tt_adgroups (
    id SERIAL PRIMARY KEY,
    adgroup_id VARCHAR(100) UNIQUE NOT NULL,
    adgroup_name VARCHAR(500),
    campaign_id VARCHAR(100) NOT NULL,
    advertiser_id VARCHAR(100) NOT NULL,
    shopping_ads_type VARCHAR(50),
    adgroup_product_source VARCHAR(50),
    adgroup_budget_mode VARCHAR(50),
    adgroup_schedule_type VARCHAR(50),
    adgroup_placements TEXT,
    adgroup_operation_status VARCHAR(50),
    adgroup_secondary_status VARCHAR(50),
    adgroup_billing_event VARCHAR(50),
    adgroup_promotion_type VARCHAR(50),
    adgroup_optimization_goal VARCHAR(50),
    adgroup_create_time TIMESTAMP,
    adgroup_modify_time TIMESTAMP,
    budget DECIMAL(20,2),
    bid_price DECIMAL(20,2),

    -- 原始数据字段
    raw_data JSONB,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE tt_adgroups IS 'TikTok Ad Group 表';
COMMENT ON COLUMN tt_adgroups.raw_data IS 'API原始返回数据(完整JSON)';

-- ============================================================
-- 5. Ad（广告）表 (tt_ads)
-- ============================================================
CREATE TABLE IF NOT EXISTS tt_ads (
    id SERIAL PRIMARY KEY,
    ad_id VARCHAR(100) UNIQUE NOT NULL,
    ad_name VARCHAR(500),
    adgroup_id VARCHAR(100) NOT NULL,
    campaign_id VARCHAR(100) NOT NULL,
    advertiser_id VARCHAR(100) NOT NULL,
    ad_text TEXT,
    call_to_action VARCHAR(50),
    landing_page_url TEXT,
    display_name VARCHAR(200),
    operation_status VARCHAR(50),
    secondary_status VARCHAR(50),
    create_time TIMESTAMP,
    modify_time TIMESTAMP,

    -- 素材ID字段
    image_ids JSONB,
    video_id VARCHAR(100),

    -- 广告格式字段
    ad_format VARCHAR(50),

    -- 原始数据字段
    raw_data JSONB,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE tt_ads IS 'TikTok Ad 表';
COMMENT ON COLUMN tt_ads.image_ids IS '图片素材ID列表';
COMMENT ON COLUMN tt_ads.video_id IS '视频素材ID';
COMMENT ON COLUMN tt_ads.ad_format IS 'Ad format type: SINGLE_IMAGE, SINGLE_VIDEO, LIVE_CONTENT, CAROUSEL_ADS, CATALOG_CAROUSEL';
COMMENT ON COLUMN tt_ads.raw_data IS 'API原始返回数据(完整JSON)';

-- ============================================================
-- 6. 小时级成效数据表 (tt_hourly_performance)
-- ============================================================
CREATE TABLE IF NOT EXISTS tt_hourly_performance (
    id BIGSERIAL PRIMARY KEY,
    advertiser_id VARCHAR(100) NOT NULL,
    campaign_id VARCHAR(100),
    campaign_name VARCHAR(500),
    adgroup_id VARCHAR(100),
    adgroup_name VARCHAR(500),
    ad_id VARCHAR(100) NOT NULL,
    stat_time_hour TIMESTAMP NOT NULL,

    -- 基础指标
    impressions BIGINT DEFAULT 0,
    clicks BIGINT DEFAULT 0,
    ctr DECIMAL(32,10) DEFAULT 0,
    spend DECIMAL(32,10) DEFAULT 0,
    cpc DECIMAL(32,10) DEFAULT 0,
    cpm DECIMAL(32,10) DEFAULT 0,

    -- 转化指标
    conversion DECIMAL(32,10) DEFAULT 0,
    conversion_rate DECIMAL(32,10) DEFAULT 0,
    cost_per_conversion DECIMAL(32,10) DEFAULT 0,
    result BIGINT DEFAULT 0,
    real_time_conversion DECIMAL(32,10) DEFAULT 0,
    real_time_cost_per_conversion DECIMAL(32,10) DEFAULT 0,
    real_time_conversion_rate DECIMAL(32,10) DEFAULT 0,
    real_time_result DECIMAL(32,10) DEFAULT 0,
    secondary_goal_result DECIMAL(32,10) DEFAULT 0,

    -- 覆盖指标
    reach DECIMAL(32,10) DEFAULT 0,
    frequency DECIMAL(32,10) DEFAULT 0,
    cost_per_1000_reached DECIMAL(32,10) DEFAULT 0,
    gross_impressions DECIMAL(32,10) DEFAULT 0,

    -- 视频指标
    video_play_actions DECIMAL(32,10) DEFAULT 0,
    video_watched_2s DECIMAL(32,10) DEFAULT 0,
    video_watched_6s DECIMAL(32,10) DEFAULT 0,
    engaged_view DECIMAL(32,10) DEFAULT 0,
    engaged_view_15s DECIMAL(32,10) DEFAULT 0,

    -- 互动指标
    engagements DECIMAL(32,10) DEFAULT 0,
    follows DECIMAL(32,10) DEFAULT 0,
    likes DECIMAL(32,10) DEFAULT 0,
    comments DECIMAL(32,10) DEFAULT 0,
    shares DECIMAL(32,10) DEFAULT 0,
    profile_visits DECIMAL(32,10) DEFAULT 0,
    anchor_clicks DECIMAL(32,10) DEFAULT 0,

    -- 应用相关指标
    app_install DECIMAL(32,10) DEFAULT 0,
    real_time_app_install DECIMAL(32,10) DEFAULT 0,
    registration DECIMAL(32,10) DEFAULT 0,
    total_registration DECIMAL(32,10) DEFAULT 0,

    -- 电商相关指标
    complete_payment DECIMAL(32,10) DEFAULT 0,
    total_purchase_value DECIMAL(32,10) DEFAULT 0,
    purchase DECIMAL(32,10) DEFAULT 0,
    total_purchase DECIMAL(32,10) DEFAULT 0,
    app_event_add_to_cart DECIMAL(32,10) DEFAULT 0,
    total_app_event_add_to_cart DECIMAL(32,10) DEFAULT 0,
    total_app_event_add_to_cart_value DECIMAL(32,10) DEFAULT 0,
    checkout DECIMAL(32,10) DEFAULT 0,
    total_checkout DECIMAL(32,10) DEFAULT 0,
    total_checkout_value DECIMAL(32,10) DEFAULT 0,
    view_content DECIMAL(32,10) DEFAULT 0,
    total_view_content DECIMAL(32,10) DEFAULT 0,
    total_view_content_value DECIMAL(32,10) DEFAULT 0,
    total_landing_page_view DECIMAL(32,10) DEFAULT 0,

    -- 其他字段
    currency VARCHAR(10),
    cash_spend DECIMAL(32,10) DEFAULT 0,
    voucher_spend DECIMAL(32,10) DEFAULT 0,

    -- 原始数据字段
    raw_data JSONB,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- 唯一约束：广告ID + 统计小时
    UNIQUE (ad_id, stat_time_hour)
);

COMMENT ON TABLE tt_hourly_performance IS 'TikTok 小时级成效数据表';
COMMENT ON COLUMN tt_hourly_performance.raw_data IS 'API原始返回数据(完整JSON)';

-- ============================================================
-- 7. 素材信息表 (tt_creatives)
-- ============================================================
CREATE TABLE IF NOT EXISTS tt_creatives (
    id BIGSERIAL PRIMARY KEY,
    asset_id VARCHAR(100) UNIQUE NOT NULL,
    ad_id VARCHAR(100),  -- 允许为 NULL
    advertiser_id VARCHAR(100) NOT NULL,
    asset_create_time TIMESTAMP,
    creative_body TEXT,
    land_page TEXT,
    image_url TEXT,
    video_url TEXT,

    -- 素材类型字段
    type VARCHAR(20),

    -- 原始数据字段
    raw_data JSONB,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE tt_creatives IS 'TikTok 素材信息表';
COMMENT ON COLUMN tt_creatives.ad_id IS '关联的广告ID（可为空，表示未关联广告的素材）';
COMMENT ON COLUMN tt_creatives.type IS '素材类型: image 或 video';
COMMENT ON COLUMN tt_creatives.raw_data IS 'API原始返回数据(完整JSON)';

-- ============================================================
-- 8. 数据同步任务表 (tt_sync_tasks)
-- ============================================================
CREATE TABLE IF NOT EXISTS tt_sync_tasks (
    id BIGSERIAL PRIMARY KEY,
    task_id VARCHAR(100) UNIQUE NOT NULL,
    task_type VARCHAR(50) NOT NULL,
    advertiser_id VARCHAR(100) NOT NULL,
    start_date DATE,
    end_date DATE,
    status VARCHAR(20) DEFAULT 'pending',
    progress INTEGER DEFAULT 0,
    error_message TEXT,
    result_summary JSONB,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE tt_sync_tasks IS 'TikTok 数据同步任务表';

-- ============================================================
-- 9. 操作日志表 (tt_changelogs)
-- ============================================================
CREATE TABLE IF NOT EXISTS tt_changelogs (
    id BIGSERIAL PRIMARY KEY,
    advertiser_id VARCHAR(100) NOT NULL,

    -- Change log details
    log_time TIMESTAMP NOT NULL,
    log_object_type VARCHAR(50),
    object_id VARCHAR(100),
    object_name VARCHAR(500),
    operator VARCHAR(200),
    source VARCHAR(100),
    app_id VARCHAR(100),

    -- Activity details
    action VARCHAR(100),
    detail_name VARCHAR(200),
    before_value TEXT,
    after_value TEXT,
    activity_details_json JSONB,

    -- Metadata
    raw_data JSONB,
    created_at TIMESTAMP DEFAULT NOW(),

    -- Unique constraint to avoid duplicates
    UNIQUE(advertiser_id, log_time, log_object_type, object_id, object_name, operator, action, detail_name)
);

COMMENT ON TABLE tt_changelogs IS '操作日志表：记录广告计划、广告组、广告的操作记录';
COMMENT ON COLUMN tt_changelogs.log_time IS '操作时间';
COMMENT ON COLUMN tt_changelogs.log_object_type IS '对象类型: Campaign, Ad group, Ad';
COMMENT ON COLUMN tt_changelogs.object_id IS '对象 ID (campaign_id, adgroup_id, ad_id)';
COMMENT ON COLUMN tt_changelogs.object_name IS '操作类别: Budget & Schedule, On/Off Status, Settings, Targeting';
COMMENT ON COLUMN tt_changelogs.operator IS '操作人邮箱';
COMMENT ON COLUMN tt_changelogs.source IS '操作来源: Marketing API, TikTok Ads Manager';
COMMENT ON COLUMN tt_changelogs.action IS '操作类型: Change, Create, Delete';
COMMENT ON COLUMN tt_changelogs.detail_name IS '详细名称: Budget, Status, Name, Smart audience, etc.';
COMMENT ON COLUMN tt_changelogs.before_value IS '修改前的值';
COMMENT ON COLUMN tt_changelogs.after_value IS '修改后的值';
COMMENT ON COLUMN tt_changelogs.activity_details_json IS '原始 activity_details JSON';

-- ============================================================
-- 10. Changelog 下载任务表 (tt_changelog_tasks)
-- ============================================================
CREATE TABLE IF NOT EXISTS tt_changelog_tasks (
    id BIGSERIAL PRIMARY KEY,
    advertiser_id VARCHAR(100) NOT NULL,

    -- Task details
    task_id VARCHAR(100) UNIQUE,
    request_id VARCHAR(100),

    -- Time range
    start_time TIMESTAMP NOT NULL,
    end_time TIMESTAMP NOT NULL,

    -- Task status
    status VARCHAR(50) DEFAULT 'PENDING',
    file_name VARCHAR(500),

    -- CSV content storage
    csv_content TEXT,

    -- Statistics
    total_records INTEGER DEFAULT 0,
    synced_records INTEGER DEFAULT 0,
    failed_records INTEGER DEFAULT 0,

    -- Error tracking
    error_message TEXT,

    -- Timestamps
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    completed_at TIMESTAMP
);

COMMENT ON TABLE tt_changelog_tasks IS 'Changelog 下载任务表';
COMMENT ON COLUMN tt_changelog_tasks.status IS '任务状态: PENDING, PROCESSING, SUCCESS, FAILED';
COMMENT ON COLUMN tt_changelog_tasks.csv_content IS '原始 CSV 内容完整存储';

-- ============================================================
-- 创建索引
-- ============================================================

-- 授权表索引
CREATE INDEX IF NOT EXISTS idx_tt_auth_tokens_app_id ON tt_auth_tokens(app_id);
CREATE INDEX IF NOT EXISTS idx_tt_auth_tokens_is_active ON tt_auth_tokens(is_active);
CREATE UNIQUE INDEX IF NOT EXISTS idx_tt_auth_tokens_user_id_unique ON tt_auth_tokens(user_id);
CREATE INDEX IF NOT EXISTS idx_tt_auth_tokens_user_id ON tt_auth_tokens(user_id);

-- 广告主表索引
CREATE INDEX IF NOT EXISTS idx_tt_advertisers_status ON tt_advertisers(status);
CREATE INDEX IF NOT EXISTS idx_tt_advertisers_sync_enabled ON tt_advertisers(sync_enabled);

-- Campaign 表索引
CREATE INDEX IF NOT EXISTS idx_tt_campaigns_advertiser_id ON tt_campaigns(advertiser_id);
CREATE INDEX IF NOT EXISTS idx_tt_campaigns_operation_status ON tt_campaigns(campaign_operation_status);
CREATE INDEX IF NOT EXISTS idx_tt_campaigns_create_time ON tt_campaigns(campaign_create_time);
CREATE INDEX IF NOT EXISTS idx_tt_campaigns_advertiser_id_status ON tt_campaigns(advertiser_id, campaign_operation_status);

-- Ad Group 表索引
CREATE INDEX IF NOT EXISTS idx_tt_adgroups_campaign_id ON tt_adgroups(campaign_id);
CREATE INDEX IF NOT EXISTS idx_tt_adgroups_advertiser_id ON tt_adgroups(advertiser_id);
CREATE INDEX IF NOT EXISTS idx_tt_adgroups_operation_status ON tt_adgroups(adgroup_operation_status);
CREATE INDEX IF NOT EXISTS idx_tt_adgroups_campaign_id_status ON tt_adgroups(campaign_id, adgroup_operation_status);

-- Ad 表索引
CREATE INDEX IF NOT EXISTS idx_tt_ads_adgroup_id ON tt_ads(adgroup_id);
CREATE INDEX IF NOT EXISTS idx_tt_ads_campaign_id ON tt_ads(campaign_id);
CREATE INDEX IF NOT EXISTS idx_tt_ads_advertiser_id ON tt_ads(advertiser_id);
CREATE INDEX IF NOT EXISTS idx_tt_ads_operation_status ON tt_ads(operation_status);
CREATE INDEX IF NOT EXISTS idx_tt_ads_video_id ON tt_ads(video_id);
CREATE INDEX IF NOT EXISTS idx_tt_ads_image_ids ON tt_ads USING GIN (image_ids);
CREATE INDEX IF NOT EXISTS idx_tt_ads_ad_format ON tt_ads(ad_format);
CREATE INDEX IF NOT EXISTS idx_tt_ads_adgroup_id_status ON tt_ads(adgroup_id, operation_status);

-- 成效数据表索引
CREATE INDEX IF NOT EXISTS idx_tt_hourly_performance_advertiser_id ON tt_hourly_performance(advertiser_id);
CREATE INDEX IF NOT EXISTS idx_tt_hourly_performance_ad_id ON tt_hourly_performance(ad_id);
CREATE INDEX IF NOT EXISTS idx_tt_hourly_performance_stat_time ON tt_hourly_performance(stat_time_hour);
CREATE INDEX IF NOT EXISTS idx_tt_hourly_performance_advertiser_time ON tt_hourly_performance(advertiser_id, stat_time_hour);
CREATE INDEX IF NOT EXISTS idx_tt_hourly_performance_ad_time ON tt_hourly_performance(ad_id, stat_time_hour);

-- 素材表索引
CREATE INDEX IF NOT EXISTS idx_tt_creatives_ad_id ON tt_creatives(ad_id) WHERE ad_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_tt_creatives_advertiser_id ON tt_creatives(advertiser_id);
CREATE INDEX IF NOT EXISTS idx_tt_creatives_type ON tt_creatives(type);

-- 同步任务表索引
CREATE INDEX IF NOT EXISTS idx_tt_sync_tasks_advertiser_id ON tt_sync_tasks(advertiser_id);
CREATE INDEX IF NOT EXISTS idx_tt_sync_tasks_status ON tt_sync_tasks(status);
CREATE INDEX IF NOT EXISTS idx_tt_sync_tasks_task_type ON tt_sync_tasks(task_type);
CREATE INDEX IF NOT EXISTS idx_tt_sync_tasks_created_at ON tt_sync_tasks(created_at);

-- Changelogs 表索引
CREATE INDEX IF NOT EXISTS idx_tt_changelogs_advertiser_id ON tt_changelogs(advertiser_id);
CREATE INDEX IF NOT EXISTS idx_tt_changelogs_log_time ON tt_changelogs(log_time DESC);
CREATE INDEX IF NOT EXISTS idx_tt_changelogs_object_type ON tt_changelogs(log_object_type);
CREATE INDEX IF NOT EXISTS idx_tt_changelogs_object_id ON tt_changelogs(object_id);
CREATE INDEX IF NOT EXISTS idx_tt_changelogs_advertiser_time ON tt_changelogs(advertiser_id, log_time DESC);
CREATE INDEX IF NOT EXISTS idx_tt_changelogs_operator ON tt_changelogs(operator);
CREATE INDEX IF NOT EXISTS idx_tt_changelogs_action ON tt_changelogs(action);
CREATE INDEX IF NOT EXISTS idx_tt_changelogs_detail_name ON tt_changelogs(detail_name);

-- Changelog Tasks 表索引
CREATE INDEX IF NOT EXISTS idx_tt_changelog_tasks_advertiser_id ON tt_changelog_tasks(advertiser_id);
CREATE INDEX IF NOT EXISTS idx_tt_changelog_tasks_task_id ON tt_changelog_tasks(task_id);
CREATE INDEX IF NOT EXISTS idx_tt_changelog_tasks_status ON tt_changelog_tasks(status);
CREATE INDEX IF NOT EXISTS idx_tt_changelog_tasks_time_range ON tt_changelog_tasks(start_time, end_time);

-- ============================================================
-- 初始化完成
-- ============================================================
-- 说明：
-- 1. 本脚本已移除所有外键约束，使用应用层面控制数据关联
-- 2. 所有表都包含 raw_data 字段用于存储API原始数据
-- 3. tt_creatives.ad_id 允许为 NULL，支持未关联广告的素材
-- 4. tt_advertisers.sync_enabled 用于手动控制哪些广告主需要同步
-- 5. 已创建所有必要的索引以优化查询性能
-- ============================================================
