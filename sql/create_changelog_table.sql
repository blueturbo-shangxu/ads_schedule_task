-- SQL Migration: Create changelog table
-- Date: 2026-02-06
-- Description: Create table to store TikTok Ads operation changelogs

-- ========================================
-- Part 1: Create Changelog Table
-- ========================================

CREATE TABLE IF NOT EXISTS tt_changelogs (
    id BIGSERIAL PRIMARY KEY,
    advertiser_id VARCHAR(100) NOT NULL,

    -- Change log details
    log_time TIMESTAMP NOT NULL,                    -- 操作时间
    log_object_type VARCHAR(50),                    -- 对象类型: Campaign, Ad group, Ad
    object_id VARCHAR(100),                         -- 对象 ID
    object_name VARCHAR(500),                       -- 对象名称: Budget & Schedule, On/Off Status, Settings, etc.
    operator VARCHAR(200),                          -- 操作人邮箱
    source VARCHAR(100),                            -- 操作来源: Marketing API, TikTok Ads Manager, etc.
    app_id VARCHAR(100),                            -- App ID

    -- Activity details (拆分为独立字段)
    action VARCHAR(100),                            -- 操作类型: Change, Create, Delete
    detail_name VARCHAR(200),                       -- 详细名称: Budget, Status, Name, etc.
    before_value TEXT,                              -- 修改前的值
    after_value TEXT,                               -- 修改后的值
    activity_details_json JSONB,                    -- 原始 activity_details JSON（保留用于复杂情况）

    -- Metadata
    raw_data JSONB,                                 -- 原始 CSV 行数据
    created_at TIMESTAMP DEFAULT NOW(),

    -- Unique constraint to avoid duplicates
    UNIQUE(advertiser_id, log_time, log_object_type, object_id, object_name, operator, action, detail_name)
);

-- ========================================
-- Part 2: Create Indexes
-- ========================================

-- Index for advertiser queries
CREATE INDEX IF NOT EXISTS idx_tt_changelogs_advertiser_id
ON tt_changelogs(advertiser_id);

-- Index for time-based queries
CREATE INDEX IF NOT EXISTS idx_tt_changelogs_log_time
ON tt_changelogs(log_time DESC);

-- Index for object type queries
CREATE INDEX IF NOT EXISTS idx_tt_changelogs_object_type
ON tt_changelogs(log_object_type);

-- Index for object ID queries
CREATE INDEX IF NOT EXISTS idx_tt_changelogs_object_id
ON tt_changelogs(object_id);

-- Composite index for common queries
CREATE INDEX IF NOT EXISTS idx_tt_changelogs_advertiser_time
ON tt_changelogs(advertiser_id, log_time DESC);

-- Index for operator queries
CREATE INDEX IF NOT EXISTS idx_tt_changelogs_operator
ON tt_changelogs(operator);

-- Index for action queries
CREATE INDEX IF NOT EXISTS idx_tt_changelogs_action
ON tt_changelogs(action);

-- Index for detail_name queries
CREATE INDEX IF NOT EXISTS idx_tt_changelogs_detail_name
ON tt_changelogs(detail_name);

-- ========================================
-- Part 3: Create Changelog Tasks Table
-- ========================================

-- Table to track changelog download tasks
CREATE TABLE IF NOT EXISTS tt_changelog_tasks (
    id BIGSERIAL PRIMARY KEY,
    advertiser_id VARCHAR(100) NOT NULL,

    -- Task details
    task_id VARCHAR(100) UNIQUE,                    -- TikTok API task_id
    request_id VARCHAR(100),                        -- Request ID

    -- Time range
    start_time TIMESTAMP NOT NULL,                  -- 查询开始时间
    end_time TIMESTAMP NOT NULL,                    -- 查询结束时间

    -- Task status
    status VARCHAR(50) DEFAULT 'PENDING',           -- PENDING, PROCESSING, SUCCESS, FAILED
    file_name VARCHAR(500),                         -- CSV 文件名

    -- CSV content storage
    csv_content TEXT,                               -- 原始 CSV 内容（完整存储）

    -- Statistics
    total_records INTEGER DEFAULT 0,                -- 总记录数
    synced_records INTEGER DEFAULT 0,               -- 已同步记录数
    failed_records INTEGER DEFAULT 0,               -- 失败记录数

    -- Error tracking
    error_message TEXT,

    -- Timestamps
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    completed_at TIMESTAMP
);

-- Index for task queries
CREATE INDEX IF NOT EXISTS idx_tt_changelog_tasks_advertiser_id
ON tt_changelog_tasks(advertiser_id);

CREATE INDEX IF NOT EXISTS idx_tt_changelog_tasks_task_id
ON tt_changelog_tasks(task_id);

CREATE INDEX IF NOT EXISTS idx_tt_changelog_tasks_status
ON tt_changelog_tasks(status);

CREATE INDEX IF NOT EXISTS idx_tt_changelog_tasks_time_range
ON tt_changelog_tasks(start_time, end_time);

-- ========================================
-- Part 4: Comments
-- ========================================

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

COMMENT ON TABLE tt_changelog_tasks IS 'Changelog 下载任务表';
COMMENT ON COLUMN tt_changelog_tasks.status IS '任务状态: PENDING, PROCESSING, SUCCESS, FAILED';
COMMENT ON COLUMN tt_changelog_tasks.csv_content IS '原始 CSV 内容完整存储';

-- ========================================
-- Part 5: Sample Queries
-- ========================================

-- Query recent changelogs
-- SELECT * FROM tt_changelogs
-- WHERE advertiser_id = '7344928260997824514'
-- ORDER BY log_time DESC
-- LIMIT 100;

-- Query changelogs by object type
-- SELECT log_object_type, COUNT(*)
-- FROM tt_changelogs
-- WHERE advertiser_id = '7344928260997824514'
-- GROUP BY log_object_type;

-- Query changelogs by operator
-- SELECT operator, COUNT(*)
-- FROM tt_changelogs
-- WHERE advertiser_id = '7344928260997824514'
-- GROUP BY operator
-- ORDER BY COUNT(*) DESC;

-- Query pending tasks
-- SELECT * FROM tt_changelog_tasks
-- WHERE status = 'PENDING'
-- ORDER BY created_at DESC;

-- ========================================
-- Part 6: Rollback (if needed)
-- ========================================

-- To rollback this migration, run:
-- DROP INDEX IF EXISTS idx_tt_changelogs_advertiser_id;
-- DROP INDEX IF EXISTS idx_tt_changelogs_log_time;
-- DROP INDEX IF EXISTS idx_tt_changelogs_object_type;
-- DROP INDEX IF EXISTS idx_tt_changelogs_object_id;
-- DROP INDEX IF EXISTS idx_tt_changelogs_advertiser_time;
-- DROP INDEX IF EXISTS idx_tt_changelogs_operator;
-- DROP INDEX IF EXISTS idx_tt_changelog_tasks_advertiser_id;
-- DROP INDEX IF EXISTS idx_tt_changelog_tasks_task_id;
-- DROP INDEX IF EXISTS idx_tt_changelog_tasks_status;
-- DROP INDEX IF EXISTS idx_tt_changelog_tasks_time_range;
-- DROP TABLE IF EXISTS tt_changelogs;
-- DROP TABLE IF EXISTS tt_changelog_tasks;
