-- SQL Migration: Add ad_format field to tt_ads table
-- Date: 2026-02-06
-- Description: Add ad_format field to store ad format type

-- ========================================
-- Part 1: Add ad_format Field
-- ========================================

-- Add ad_format field
ALTER TABLE tt_ads
ADD COLUMN IF NOT EXISTS ad_format VARCHAR(50);

-- Add comment
COMMENT ON COLUMN tt_ads.ad_format IS 'Ad format type: SINGLE_IMAGE, SINGLE_VIDEO, LIVE_CONTENT, CAROUSEL_ADS, CATALOG_CAROUSEL';

-- ========================================
-- Part 2: Create Index on ad_format
-- ========================================

-- Create index for faster filtering
CREATE INDEX IF NOT EXISTS idx_tt_ads_ad_format
ON tt_ads(ad_format);

-- ========================================
-- Part 3: Verification Queries
-- ========================================

-- Verify new column
SELECT
    column_name,
    data_type,
    character_maximum_length,
    is_nullable
FROM information_schema.columns
WHERE table_name = 'tt_ads'
    AND column_name = 'ad_format';

-- Expected output:
-- ad_format | character varying | 50 | YES

-- Verify index
SELECT
    indexname,
    indexdef
FROM pg_indexes
WHERE tablename = 'tt_ads'
    AND indexname = 'idx_tt_ads_ad_format';

-- Expected output:
-- idx_tt_ads_ad_format | CREATE INDEX idx_tt_ads_ad_format ON tt_ads USING btree (ad_format)

-- ========================================
-- Part 4: Sample Data Check
-- ========================================

-- Check table structure
\d tt_ads

-- Count records by ad_format
SELECT
    ad_format,
    COUNT(*) as count
FROM tt_ads
GROUP BY ad_format
ORDER BY count DESC;

-- ========================================
-- Part 5: Data Analysis (Optional)
-- ========================================

-- Check which ads have image_ids (should be SINGLE_IMAGE or CAROUSEL_ADS)
SELECT
    ad_format,
    COUNT(*) as count,
    COUNT(CASE WHEN image_ids IS NOT NULL THEN 1 END) as with_image_ids,
    COUNT(CASE WHEN video_id IS NOT NULL THEN 1 END) as with_video_id
FROM tt_ads
GROUP BY ad_format
ORDER BY count DESC;

-- ========================================
-- Notes
-- ========================================

-- 1. Valid ad_format values:
--    - SINGLE_IMAGE: Single image ad
--    - SINGLE_VIDEO: Single video ad
--    - LIVE_CONTENT: Live streaming ad
--    - CAROUSEL_ADS: Carousel ad with multiple images
--    - CATALOG_CAROUSEL: Catalog carousel ad
--
-- 2. The field is nullable to allow for backward compatibility with existing records
--
-- 3. Index is created to optimize queries that filter by ad_format
--
-- 4. When syncing creatives, filter by ad_format to only get relevant creative IDs

-- ========================================
-- Rollback (if needed)
-- ========================================

-- To rollback this migration, run:
-- DROP INDEX IF EXISTS idx_tt_ads_ad_format;
-- ALTER TABLE tt_ads DROP COLUMN IF EXISTS ad_format;
