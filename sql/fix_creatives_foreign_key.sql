-- 修复外键约束 - 允许 ad_id 为 NULL
-- 执行日期: 2024-02-05

-- 1. 删除旧的外键约束
ALTER TABLE tt_creatives
DROP CONSTRAINT IF EXISTS tt_creatives_ad_id_fkey;

-- 2. 修改 ad_id 列允许 NULL
ALTER TABLE tt_creatives
ALTER COLUMN ad_id DROP NOT NULL;

-- 3. 重新创建外键约束（允许NULL）
ALTER TABLE tt_creatives
ADD CONSTRAINT tt_creatives_ad_id_fkey
FOREIGN KEY (ad_id) REFERENCES tt_ads(ad_id)
ON DELETE CASCADE;

-- 注意：PostgreSQL 的外键约束默认允许 NULL 值
-- NULL 值不会检查外键约束，这是我们想要的行为

-- 4. 验证修改
SELECT
    constraint_name,
    table_name,
    column_name
FROM information_schema.key_column_usage
WHERE table_name = 'tt_creatives'
    AND column_name = 'ad_id';

-- 5. 清理已有的空字符串数据（如果有）
UPDATE tt_creatives
SET ad_id = NULL
WHERE ad_id = '';
