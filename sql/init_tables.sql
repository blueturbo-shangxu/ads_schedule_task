-- TikTok Ads 数据管理系统 - 数据库初始化脚本
-- 数据库: PostgreSQL
-- 所有表以 tt_ 开头

-- ============================================================
-- 1. 授权信息表
-- ============================================================
CREATE TABLE IF NOT EXISTS tt_auth_tokens (
    id SERIAL PRIMARY KEY,
    app_id VARCHAR(100) NOT NULL,
    access_token TEXT NOT NULL,
    refresh_token TEXT,
    advertiser_ids JSONB,
    scope JSONB,
    expires_at TIMESTAMP,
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
COMMENT ON COLUMN tt_auth_tokens.created_at IS '创建时间';
COMMENT ON COLUMN tt_auth_tokens.updated_at IS '更新时间';
COMMENT ON COLUMN tt_auth_tokens.is_active IS '是否有效';

-- ============================================================
-- 2. 广告主信息表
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
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE tt_advertisers IS 'TikTok 广告主信息表';
COMMENT ON COLUMN tt_advertisers.advertiser_id IS '广告主ID';
COMMENT ON COLUMN tt_advertisers.advertiser_name IS '广告主名称';
COMMENT ON COLUMN tt_advertisers.currency IS '货币';
COMMENT ON COLUMN tt_advertisers.timezone IS '时区';
COMMENT ON COLUMN tt_advertisers.status IS '状态';

-- ============================================================
-- 3. Campaign（推广系列）表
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
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (advertiser_id) REFERENCES tt_advertisers(advertiser_id) ON DELETE CASCADE
);

COMMENT ON TABLE tt_campaigns IS 'TikTok Campaign 表';

-- ============================================================
-- 4. Ad Group（广告组）表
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
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (campaign_id) REFERENCES tt_campaigns(campaign_id) ON DELETE CASCADE,
    FOREIGN KEY (advertiser_id) REFERENCES tt_advertisers(advertiser_id) ON DELETE CASCADE
);

COMMENT ON TABLE tt_adgroups IS 'TikTok Ad Group 表';

-- ============================================================
-- 5. Ad（广告）表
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
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (adgroup_id) REFERENCES tt_adgroups(adgroup_id) ON DELETE CASCADE,
    FOREIGN KEY (campaign_id) REFERENCES tt_campaigns(campaign_id) ON DELETE CASCADE,
    FOREIGN KEY (advertiser_id) REFERENCES tt_advertisers(advertiser_id) ON DELETE CASCADE
);

COMMENT ON TABLE tt_ads IS 'TikTok Ad 表';

-- ============================================================
-- 6. 小时级成效数据表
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

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- 唯一约束：广告ID + 统计小时
    UNIQUE (ad_id, stat_time_hour),
    FOREIGN KEY (advertiser_id) REFERENCES tt_advertisers(advertiser_id) ON DELETE CASCADE
);

COMMENT ON TABLE tt_hourly_performance IS 'TikTok 小时级成效数据表';

-- ============================================================
-- 7. 素材信息表
-- ============================================================
CREATE TABLE IF NOT EXISTS tt_creatives (
    id BIGSERIAL PRIMARY KEY,
    asset_id VARCHAR(100) UNIQUE NOT NULL,
    ad_id VARCHAR(100) NOT NULL,
    advertiser_id VARCHAR(100) NOT NULL,
    asset_create_time TIMESTAMP,
    creative_body TEXT,
    land_page TEXT,
    image_url TEXT,
    video_url TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (ad_id) REFERENCES tt_ads(ad_id) ON DELETE CASCADE,
    FOREIGN KEY (advertiser_id) REFERENCES tt_advertisers(advertiser_id) ON DELETE CASCADE
);

COMMENT ON TABLE tt_creatives IS 'TikTok 素材信息表';

-- ============================================================
-- 8. 数据同步任务表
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
-- 创建索引
-- ============================================================

-- 授权表索引
CREATE INDEX IF NOT EXISTS idx_tt_auth_tokens_app_id ON tt_auth_tokens(app_id);
CREATE INDEX IF NOT EXISTS idx_tt_auth_tokens_is_active ON tt_auth_tokens(is_active);

-- 广告主表索引
CREATE INDEX IF NOT EXISTS idx_tt_advertisers_status ON tt_advertisers(status);

-- Campaign 表索引
CREATE INDEX IF NOT EXISTS idx_tt_campaigns_advertiser_id ON tt_campaigns(advertiser_id);
CREATE INDEX IF NOT EXISTS idx_tt_campaigns_operation_status ON tt_campaigns(campaign_operation_status);
CREATE INDEX IF NOT EXISTS idx_tt_campaigns_create_time ON tt_campaigns(campaign_create_time);

-- Ad Group 表索引
CREATE INDEX IF NOT EXISTS idx_tt_adgroups_campaign_id ON tt_adgroups(campaign_id);
CREATE INDEX IF NOT EXISTS idx_tt_adgroups_advertiser_id ON tt_adgroups(advertiser_id);
CREATE INDEX IF NOT EXISTS idx_tt_adgroups_operation_status ON tt_adgroups(adgroup_operation_status);

-- Ad 表索引
CREATE INDEX IF NOT EXISTS idx_tt_ads_adgroup_id ON tt_ads(adgroup_id);
CREATE INDEX IF NOT EXISTS idx_tt_ads_campaign_id ON tt_ads(campaign_id);
CREATE INDEX IF NOT EXISTS idx_tt_ads_advertiser_id ON tt_ads(advertiser_id);
CREATE INDEX IF NOT EXISTS idx_tt_ads_operation_status ON tt_ads(operation_status);

-- 成效数据表索引
CREATE INDEX IF NOT EXISTS idx_tt_hourly_performance_advertiser_id ON tt_hourly_performance(advertiser_id);
CREATE INDEX IF NOT EXISTS idx_tt_hourly_performance_ad_id ON tt_hourly_performance(ad_id);
CREATE INDEX IF NOT EXISTS idx_tt_hourly_performance_stat_time ON tt_hourly_performance(stat_time_hour);
CREATE INDEX IF NOT EXISTS idx_tt_hourly_performance_advertiser_time ON tt_hourly_performance(advertiser_id, stat_time_hour);
CREATE INDEX IF NOT EXISTS idx_tt_hourly_performance_ad_time ON tt_hourly_performance(ad_id, stat_time_hour);

-- 素材表索引
CREATE INDEX IF NOT EXISTS idx_tt_creatives_ad_id ON tt_creatives(ad_id);
CREATE INDEX IF NOT EXISTS idx_tt_creatives_advertiser_id ON tt_creatives(advertiser_id);

-- 同步任务表索引
CREATE INDEX IF NOT EXISTS idx_tt_sync_tasks_advertiser_id ON tt_sync_tasks(advertiser_id);
CREATE INDEX IF NOT EXISTS idx_tt_sync_tasks_status ON tt_sync_tasks(status);
CREATE INDEX IF NOT EXISTS idx_tt_sync_tasks_task_type ON tt_sync_tasks(task_type);
CREATE INDEX IF NOT EXISTS idx_tt_sync_tasks_created_at ON tt_sync_tasks(created_at);
