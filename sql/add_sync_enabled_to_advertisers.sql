-- Add sync_enabled field to tt_advertisers table
-- This field is used to manually mark which advertisers should be synced by daily tasks

-- Add the sync_enabled column with default value false
ALTER TABLE tt_advertisers
ADD COLUMN IF NOT EXISTS sync_enabled BOOLEAN NOT NULL DEFAULT FALSE;

-- Create index for efficient filtering
CREATE INDEX IF NOT EXISTS idx_tt_advertisers_sync_enabled
ON tt_advertisers (sync_enabled);

-- Add comment to explain the field
COMMENT ON COLUMN tt_advertisers.sync_enabled IS 'Manual flag to enable/disable data sync for this advertiser. Only advertisers with sync_enabled=true will be synced by daily tasks.';
