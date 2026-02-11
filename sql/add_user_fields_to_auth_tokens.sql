-- SQL Migration: Add user information fields to tt_auth_tokens table
-- Date: 2024-02-06
-- Description: Add user_id, display_name, email, user_create_time, user_avatar_url fields
--              and create unique index on user_id

-- ========================================
-- Part 1: Add User Information Fields
-- ========================================

-- Add user_id field (unique)
ALTER TABLE tt_auth_tokens
ADD COLUMN IF NOT EXISTS user_id VARCHAR(100);

-- Add display_name field
ALTER TABLE tt_auth_tokens
ADD COLUMN IF NOT EXISTS display_name VARCHAR(200);

-- Add email field
ALTER TABLE tt_auth_tokens
ADD COLUMN IF NOT EXISTS email VARCHAR(200);

-- Add user_create_time field
ALTER TABLE tt_auth_tokens
ADD COLUMN IF NOT EXISTS user_create_time TIMESTAMP;

-- Add user_avatar_url field
ALTER TABLE tt_auth_tokens
ADD COLUMN IF NOT EXISTS user_avatar_url TEXT;

-- ========================================
-- Part 2: Create Unique Index on user_id
-- ========================================

-- Create unique index on user_id
CREATE UNIQUE INDEX IF NOT EXISTS idx_tt_auth_tokens_user_id_unique
ON tt_auth_tokens(user_id);

-- Also create regular index for faster lookups
CREATE INDEX IF NOT EXISTS idx_tt_auth_tokens_user_id
ON tt_auth_tokens(user_id);

-- ========================================
-- Part 3: Verification Queries
-- ========================================

-- Verify new columns
SELECT
    column_name,
    data_type,
    character_maximum_length,
    is_nullable
FROM information_schema.columns
WHERE table_name = 'tt_auth_tokens'
    AND column_name IN ('user_id', 'display_name', 'email', 'user_create_time', 'user_avatar_url')
ORDER BY column_name;

-- Expected output:
-- user_id              | character varying | 100  | YES
-- display_name         | character varying | 200  | YES
-- email                | character varying | 200  | YES
-- user_create_time     | timestamp         | NULL | YES
-- user_avatar_url      | text              | NULL | YES

-- Verify indexes
SELECT
    indexname,
    indexdef
FROM pg_indexes
WHERE tablename = 'tt_auth_tokens'
    AND indexname LIKE '%user_id%'
ORDER BY indexname;

-- Expected output:
-- idx_tt_auth_tokens_user_id        | CREATE INDEX idx_tt_auth_tokens_user_id ON tt_auth_tokens USING btree (user_id)
-- idx_tt_auth_tokens_user_id_unique | CREATE UNIQUE INDEX idx_tt_auth_tokens_user_id_unique ON tt_auth_tokens USING btree (user_id)

-- ========================================
-- Part 4: Sample Data Check
-- ========================================

-- Check table structure
\d tt_auth_tokens

-- Count records with user_id
SELECT
    COUNT(*) as total_records,
    COUNT(user_id) as records_with_user_id,
    COUNT(DISTINCT user_id) as unique_users
FROM tt_auth_tokens;

-- ========================================
-- Notes
-- ========================================

-- 1. The user_id field has a UNIQUE constraint, so each user can only have one active token record
-- 2. When a user logs in again, the existing record will be updated (upsert based on user_id)
-- 3. All new fields are nullable to allow for backward compatibility
-- 4. The unique index will prevent duplicate user_id entries
-- 5. If user_id is NULL (for old records), the unique constraint is not violated

-- ========================================
-- Rollback (if needed)
-- ========================================

-- To rollback this migration, run:
-- DROP INDEX IF EXISTS idx_tt_auth_tokens_user_id_unique;
-- DROP INDEX IF EXISTS idx_tt_auth_tokens_user_id;
-- ALTER TABLE tt_auth_tokens DROP COLUMN IF EXISTS user_id;
-- ALTER TABLE tt_auth_tokens DROP COLUMN IF EXISTS display_name;
-- ALTER TABLE tt_auth_tokens DROP COLUMN IF EXISTS email;
-- ALTER TABLE tt_auth_tokens DROP COLUMN IF EXISTS user_create_time;
-- ALTER TABLE tt_auth_tokens DROP COLUMN IF EXISTS user_avatar_url;
