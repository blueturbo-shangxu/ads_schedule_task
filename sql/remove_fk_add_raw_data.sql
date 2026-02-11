-- 数据库结构优化 - 移除外键约束，添加 raw_data 字段
-- 执行日期: 2024-02-05
-- 说明: 移除所有表的外键约束，使用应用层面控制数据关联

-- ============================================================
-- 第一部分: 移除所有外键约束
-- ============================================================

-- 1. tt_creatives 表 - 移除外键约束
ALTER TABLE tt_creatives
DROP CONSTRAINT IF EXISTS tt_creatives_ad_id_fkey;

ALTER TABLE tt_creatives
DROP CONSTRAINT IF EXISTS tt_creatives_advertiser_id_fkey;

-- 2. tt_ads 表 - 移除外键约束
ALTER TABLE tt_ads
DROP CONSTRAINT IF EXISTS tt_ads_adgroup_id_fkey;

ALTER TABLE tt_ads
DROP CONSTRAINT IF EXISTS tt_ads_campaign_id_fkey;

ALTER TABLE tt_ads
DROP CONSTRAINT IF EXISTS tt_ads_advertiser_id_fkey;

-- 3. tt_adgroups 表 - 移除外键约束
ALTER TABLE tt_adgroups
DROP CONSTRAINT IF EXISTS tt_adgroups_campaign_id_fkey;

ALTER TABLE tt_adgroups
DROP CONSTRAINT IF EXISTS tt_adgroups_advertiser_id_fkey;

-- 4. tt_campaigns 表 - 移除外键约束
ALTER TABLE tt_campaigns
DROP CONSTRAINT IF EXISTS tt_campaigns_advertiser_id_fkey;

-- 5. tt_hourly_performance 表 - 移除外键约束
ALTER TABLE tt_hourly_performance
DROP CONSTRAINT IF EXISTS tt_hourly_performance_advertiser_id_fkey;

-- ============================================================
-- 第二部分: 添加 raw_data 字段
-- ============================================================

-- 0. Advertiser 表添加 raw_data 字段
ALTER TABLE tt_advertisers
ADD COLUMN IF NOT EXISTS raw_data JSONB;

COMMENT ON COLUMN tt_advertisers.raw_data IS 'API原始返回数据(完整JSON)';

-- 1. Campaign 表添加 raw_data 字段
ALTER TABLE tt_campaigns
ADD COLUMN IF NOT EXISTS raw_data JSONB;

COMMENT ON COLUMN tt_campaigns.raw_data IS 'API原始返回数据(完整JSON)';

-- 2. Ad Group 表添加 raw_data 字段
ALTER TABLE tt_adgroups
ADD COLUMN IF NOT EXISTS raw_data JSONB;

COMMENT ON COLUMN tt_adgroups.raw_data IS 'API原始返回数据(完整JSON)';

-- 3. Ad 表添加 raw_data, image_ids 和 video_id 字段
ALTER TABLE tt_ads
ADD COLUMN IF NOT EXISTS raw_data JSONB;

ALTER TABLE tt_ads
ADD COLUMN IF NOT EXISTS image_ids JSONB;

ALTER TABLE tt_ads
ADD COLUMN IF NOT EXISTS video_id VARCHAR(100);

COMMENT ON COLUMN tt_ads.raw_data IS 'API原始返回数据(完整JSON)';
COMMENT ON COLUMN tt_ads.image_ids IS '图片素材ID列表';
COMMENT ON COLUMN tt_ads.video_id IS '视频素材ID';

-- 4. Creatives 表添加 raw_data 和 type 字段
ALTER TABLE tt_creatives
ADD COLUMN IF NOT EXISTS raw_data JSONB;

ALTER TABLE tt_creatives
ADD COLUMN IF NOT EXISTS type VARCHAR(20);

COMMENT ON COLUMN tt_creatives.raw_data IS 'API原始返回数据(完整JSON)';
COMMENT ON COLUMN tt_creatives.type IS '素材类型: image 或 video';

-- 5. 修改 ad_id 允许 NULL（移除 NOT NULL 约束）
ALTER TABLE tt_creatives
ALTER COLUMN ad_id DROP NOT NULL;

COMMENT ON COLUMN tt_creatives.ad_id IS '关联的广告ID（可为空，表示未关联广告的素材）';

-- 6. HourlyPerformance 表添加 raw_data 字段
ALTER TABLE tt_hourly_performance
ADD COLUMN IF NOT EXISTS raw_data JSONB;

COMMENT ON COLUMN tt_hourly_performance.raw_data IS 'API原始返回数据(完整JSON)';

-- ============================================================
-- 第三部分: 创建索引优化查询性能
-- ============================================================

-- Ad 表索引
CREATE INDEX IF NOT EXISTS idx_tt_ads_video_id ON tt_ads(video_id);
CREATE INDEX IF NOT EXISTS idx_tt_ads_image_ids ON tt_ads USING GIN (image_ids);

-- 创建常用关联查询的索引（替代外键约束）
CREATE INDEX IF NOT EXISTS idx_tt_campaigns_advertiser_id_status
    ON tt_campaigns(advertiser_id, campaign_operation_status);

CREATE INDEX IF NOT EXISTS idx_tt_adgroups_campaign_id_status
    ON tt_adgroups(campaign_id, adgroup_operation_status);

CREATE INDEX IF NOT EXISTS idx_tt_ads_adgroup_id_status
    ON tt_ads(adgroup_id, operation_status);

CREATE INDEX IF NOT EXISTS idx_tt_creatives_ad_id
    ON tt_creatives(ad_id) WHERE ad_id IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_tt_creatives_advertiser_id
    ON tt_creatives(advertiser_id);

CREATE INDEX IF NOT EXISTS idx_tt_creatives_type
    ON tt_creatives(type);

-- ============================================================
-- 第四部分: 数据清理
-- ============================================================

-- 将已有的空字符串 ad_id 转换为 NULL
UPDATE tt_creatives
SET ad_id = NULL
WHERE ad_id = '';

-- ============================================================
-- 验证更新结果
-- ============================================================

-- 检查外键约束是否已移除
SELECT
    tc.constraint_name,
    tc.table_name,
    tc.constraint_type
FROM information_schema.table_constraints AS tc
WHERE tc.table_name IN ('tt_campaigns', 'tt_adgroups', 'tt_ads', 'tt_creatives', 'tt_hourly_performance')
    AND tc.constraint_type = 'FOREIGN KEY';
-- 预期: 0 行（所有外键已移除）

-- 检查新字段
SELECT
    table_name,
    column_name,
    data_type,
    is_nullable
FROM information_schema.columns
WHERE table_name IN ('tt_campaigns', 'tt_adgroups', 'tt_ads', 'tt_creatives')
    AND column_name IN ('raw_data', 'image_ids', 'video_id')
ORDER BY table_name, column_name;
-- 预期: 显示所有新增字段

-- 检查索引
SELECT
    tablename,
    indexname,
    indexdef
FROM pg_indexes
WHERE tablename IN ('tt_campaigns', 'tt_adgroups', 'tt_ads', 'tt_creatives')
    AND (indexname LIKE '%raw_data%' OR indexname LIKE '%video_id%' OR indexname LIKE '%image_ids%')
ORDER BY tablename, indexname;

-- ============================================================
-- 回滚脚本（如需恢复外键约束）
-- ============================================================

/*
-- 如果需要恢复外键约束，执行以下语句：

ALTER TABLE tt_campaigns
ADD CONSTRAINT tt_campaigns_advertiser_id_fkey
FOREIGN KEY (advertiser_id) REFERENCES tt_advertisers(advertiser_id) ON DELETE CASCADE;

ALTER TABLE tt_adgroups
ADD CONSTRAINT tt_adgroups_campaign_id_fkey
FOREIGN KEY (campaign_id) REFERENCES tt_campaigns(campaign_id) ON DELETE CASCADE;

ALTER TABLE tt_adgroups
ADD CONSTRAINT tt_adgroups_advertiser_id_fkey
FOREIGN KEY (advertiser_id) REFERENCES tt_advertisers(advertiser_id) ON DELETE CASCADE;

ALTER TABLE tt_ads
ADD CONSTRAINT tt_ads_adgroup_id_fkey
FOREIGN KEY (adgroup_id) REFERENCES tt_adgroups(adgroup_id) ON DELETE CASCADE;

ALTER TABLE tt_ads
ADD CONSTRAINT tt_ads_campaign_id_fkey
FOREIGN KEY (campaign_id) REFERENCES tt_campaigns(campaign_id) ON DELETE CASCADE;

ALTER TABLE tt_ads
ADD CONSTRAINT tt_ads_advertiser_id_fkey
FOREIGN KEY (advertiser_id) REFERENCES tt_advertisers(advertiser_id) ON DELETE CASCADE;

ALTER TABLE tt_creatives
ADD CONSTRAINT tt_creatives_ad_id_fkey
FOREIGN KEY (ad_id) REFERENCES tt_ads(ad_id) ON DELETE CASCADE;

ALTER TABLE tt_creatives
ADD CONSTRAINT tt_creatives_advertiser_id_fkey
FOREIGN KEY (advertiser_id) REFERENCES tt_advertisers(advertiser_id) ON DELETE CASCADE;

ALTER TABLE tt_hourly_performance
ADD CONSTRAINT tt_hourly_performance_advertiser_id_fkey
FOREIGN KEY (advertiser_id) REFERENCES tt_advertisers(advertiser_id) ON DELETE CASCADE;
*/
