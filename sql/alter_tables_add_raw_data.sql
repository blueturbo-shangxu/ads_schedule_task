-- 数据库表结构更新 - 添加 raw_data 和素材ID字段
-- 执行日期: 2024-02-05

-- ============================================================
-- 1. Campaign 表添加 raw_data 字段
-- ============================================================
ALTER TABLE tt_campaigns
ADD COLUMN IF NOT EXISTS raw_data JSONB;

COMMENT ON COLUMN tt_campaigns.raw_data IS 'API原始返回数据(完整JSON)';

-- ============================================================
-- 2. Ad Group 表添加 raw_data 字段
-- ============================================================
ALTER TABLE tt_adgroups
ADD COLUMN IF NOT EXISTS raw_data JSONB;

COMMENT ON COLUMN tt_adgroups.raw_data IS 'API原始返回数据(完整JSON)';

-- ============================================================
-- 3. Ad 表添加 raw_data, image_ids 和 video_id 字段
-- ============================================================
ALTER TABLE tt_ads
ADD COLUMN IF NOT EXISTS raw_data JSONB;

ALTER TABLE tt_ads
ADD COLUMN IF NOT EXISTS image_ids JSONB;

ALTER TABLE tt_ads
ADD COLUMN IF NOT EXISTS video_id VARCHAR(100);

COMMENT ON COLUMN tt_ads.raw_data IS 'API原始返回数据(完整JSON)';
COMMENT ON COLUMN tt_ads.image_ids IS '图片素材ID列表';
COMMENT ON COLUMN tt_ads.video_id IS '视频素材ID';

-- ============================================================
-- 4. 创建索引优化查询性能
-- ============================================================

-- Ad 表索引
CREATE INDEX IF NOT EXISTS idx_tt_ads_video_id ON tt_ads(video_id);
CREATE INDEX IF NOT EXISTS idx_tt_ads_image_ids ON tt_ads USING GIN (image_ids);

-- 验证更新
-- SELECT column_name, data_type, is_nullable
-- FROM information_schema.columns
-- WHERE table_name IN ('tt_campaigns', 'tt_adgroups', 'tt_ads')
--   AND column_name IN ('raw_data', 'image_ids', 'video_id')
-- ORDER BY table_name, column_name;
