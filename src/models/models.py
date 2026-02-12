"""SQLAlchemy ORM models"""
from sqlalchemy import (
    Column, Integer, BigInteger, String, Text, TIMESTAMP, Boolean,
    DECIMAL, Date, ForeignKey, UniqueConstraint, Index
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func
from .database import Base


class AuthToken(Base):
    """TikTok authorization tokens table"""
    __tablename__ = 'tt_auth_tokens'

    id = Column(Integer, primary_key=True)
    app_id = Column(String(100), nullable=False)
    access_token = Column(Text, nullable=False)
    refresh_token = Column(Text)
    advertiser_ids = Column(JSONB)
    scope = Column(JSONB)
    expires_at = Column(TIMESTAMP)

    # User information fields
    user_id = Column(String(100), unique=True)
    display_name = Column(String(200))
    email = Column(String(200))
    user_create_time = Column(TIMESTAMP)
    user_avatar_url = Column(Text)

    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    is_active = Column(Boolean, default=True)

    __table_args__ = (
        Index('idx_tt_auth_tokens_app_id', 'app_id'),
        Index('idx_tt_auth_tokens_is_active', 'is_active'),
        Index('idx_tt_auth_tokens_user_id', 'user_id'),
    )


class Advertiser(Base):
    """TikTok advertiser information table"""
    __tablename__ = 'tt_advertisers'

    id = Column(Integer, primary_key=True)
    advertiser_id = Column(String(100), unique=True, nullable=False)
    advertiser_name = Column(String(200))
    currency = Column(String(10))
    timezone = Column(String(50))
    status = Column(String(50))
    account_create_time = Column(TIMESTAMP)
    account_approved_time = Column(TIMESTAMP)
    settlement_entity_id = Column(String(100))
    raw_data = Column(JSONB)
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())

    # Manual sync flag - only advertisers with sync_enabled=True will be synced
    sync_enabled = Column(Boolean, default=False, nullable=False)

    __table_args__ = (
        Index('idx_tt_advertisers_status', 'status'),
        Index('idx_tt_advertisers_sync_enabled', 'sync_enabled'),
    )


class Campaign(Base):
    """TikTok campaign table"""
    __tablename__ = 'tt_campaigns'

    id = Column(Integer, primary_key=True)
    campaign_id = Column(String(100), unique=True, nullable=False)
    campaign_name = Column(String(500))
    advertiser_id = Column(String(100), nullable=False)  # 移除外键约束
    campaign_type = Column(String(50))
    campaign_budget_mode = Column(String(50))
    campaign_objective = Column(String(50))
    campaign_objective_type = Column(String(50))
    campaign_product_source = Column(String(50))
    campaign_operation_status = Column(String(50))
    campaign_secondary_status = Column(String(50))
    campaign_create_time = Column(TIMESTAMP)
    campaign_modify_time = Column(TIMESTAMP)
    budget = Column(DECIMAL(20, 2))
    raw_data = Column(JSONB)
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        Index('idx_tt_campaigns_advertiser_id', 'advertiser_id'),
        Index('idx_tt_campaigns_operation_status', 'campaign_operation_status'),
        Index('idx_tt_campaigns_create_time', 'campaign_create_time'),
    )


class AdGroup(Base):
    """TikTok ad group table"""
    __tablename__ = 'tt_adgroups'

    id = Column(Integer, primary_key=True)
    adgroup_id = Column(String(100), unique=True, nullable=False)
    adgroup_name = Column(String(500))
    campaign_id = Column(String(100), nullable=False)  # 移除外键约束
    advertiser_id = Column(String(100), nullable=False)  # 移除外键约束
    shopping_ads_type = Column(String(50))
    adgroup_product_source = Column(String(50))
    adgroup_budget_mode = Column(String(50))
    adgroup_schedule_type = Column(String(50))
    adgroup_placements = Column(Text)
    adgroup_operation_status = Column(String(50))
    adgroup_secondary_status = Column(String(50))
    adgroup_billing_event = Column(String(50))
    adgroup_promotion_type = Column(String(50))
    adgroup_optimization_goal = Column(String(50))
    adgroup_create_time = Column(TIMESTAMP)
    adgroup_modify_time = Column(TIMESTAMP)
    budget = Column(DECIMAL(20, 2))
    bid_price = Column(DECIMAL(20, 2))
    raw_data = Column(JSONB)
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        Index('idx_tt_adgroups_campaign_id', 'campaign_id'),
        Index('idx_tt_adgroups_advertiser_id', 'advertiser_id'),
        Index('idx_tt_adgroups_operation_status', 'adgroup_operation_status'),
    )


class Ad(Base):
    """TikTok ad table"""
    __tablename__ = 'tt_ads'

    id = Column(Integer, primary_key=True)
    ad_id = Column(String(100), unique=True, nullable=False)
    ad_name = Column(String(500))
    adgroup_id = Column(String(100), nullable=False)  # 移除外键约束
    campaign_id = Column(String(100), nullable=False)  # 移除外键约束
    advertiser_id = Column(String(100), nullable=False)  # 移除外键约束
    ad_text = Column(Text)
    call_to_action = Column(String(50))
    landing_page_url = Column(Text)
    display_name = Column(String(200))
    operation_status = Column(String(50))
    secondary_status = Column(String(50))
    create_time = Column(TIMESTAMP)
    modify_time = Column(TIMESTAMP)
    image_ids = Column(JSONB)
    video_id = Column(String(100))
    ad_format = Column(String(50))  # Ad format: SINGLE_IMAGE, SINGLE_VIDEO, LIVE_CONTENT, CAROUSEL_ADS, CATALOG_CAROUSEL
    raw_data = Column(JSONB)
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        Index('idx_tt_ads_adgroup_id', 'adgroup_id'),
        Index('idx_tt_ads_campaign_id', 'campaign_id'),
        Index('idx_tt_ads_advertiser_id', 'advertiser_id'),
        Index('idx_tt_ads_operation_status', 'operation_status'),
        Index('idx_tt_ads_video_id', 'video_id'),
        Index('idx_tt_ads_ad_format', 'ad_format'),
    )


class HourlyPerformance(Base):
    """TikTok hourly performance data table"""
    __tablename__ = 'tt_hourly_performance'

    id = Column(BigInteger, primary_key=True)
    advertiser_id = Column(String(100), nullable=False)
    campaign_id = Column(String(100))
    campaign_name = Column(String(500))
    adgroup_id = Column(String(100))
    adgroup_name = Column(String(500))
    ad_id = Column(String(100), nullable=False)
    stat_time_hour = Column(TIMESTAMP, nullable=False)

    # Basic metrics
    impressions = Column(BigInteger, default=0)
    clicks = Column(BigInteger, default=0)
    ctr = Column(DECIMAL(32, 10), default=0)
    spend = Column(DECIMAL(32, 10), default=0)
    cpc = Column(DECIMAL(32, 10), default=0)
    cpm = Column(DECIMAL(32, 10), default=0)

    # Conversion metrics
    conversion = Column(DECIMAL(32, 10), default=0)
    conversion_rate = Column(DECIMAL(32, 10), default=0)
    cost_per_conversion = Column(DECIMAL(32, 10), default=0)
    result = Column(BigInteger, default=0)
    real_time_conversion = Column(DECIMAL(32, 10), default=0)
    real_time_cost_per_conversion = Column(DECIMAL(32, 10), default=0)
    real_time_conversion_rate = Column(DECIMAL(32, 10), default=0)
    real_time_result = Column(DECIMAL(32, 10), default=0)
    secondary_goal_result = Column(DECIMAL(32, 10), default=0)

    # Reach metrics
    reach = Column(DECIMAL(32, 10), default=0)
    frequency = Column(DECIMAL(32, 10), default=0)
    cost_per_1000_reached = Column(DECIMAL(32, 10), default=0)
    gross_impressions = Column(DECIMAL(32, 10), default=0)

    # Video metrics
    video_play_actions = Column(DECIMAL(32, 10), default=0)
    video_watched_2s = Column(DECIMAL(32, 10), default=0)
    video_watched_6s = Column(DECIMAL(32, 10), default=0)
    engaged_view = Column(DECIMAL(32, 10), default=0)
    engaged_view_15s = Column(DECIMAL(32, 10), default=0)

    # Engagement metrics
    engagements = Column(DECIMAL(32, 10), default=0)
    follows = Column(DECIMAL(32, 10), default=0)
    likes = Column(DECIMAL(32, 10), default=0)
    comments = Column(DECIMAL(32, 10), default=0)
    shares = Column(DECIMAL(32, 10), default=0)
    profile_visits = Column(DECIMAL(32, 10), default=0)
    anchor_clicks = Column(DECIMAL(32, 10), default=0)

    # App metrics
    app_install = Column(DECIMAL(32, 10), default=0)
    real_time_app_install = Column(DECIMAL(32, 10), default=0)
    registration = Column(DECIMAL(32, 10), default=0)
    total_registration = Column(DECIMAL(32, 10), default=0)

    # E-commerce metrics
    complete_payment = Column(DECIMAL(32, 10), default=0)
    total_purchase_value = Column(DECIMAL(32, 10), default=0)
    purchase = Column(DECIMAL(32, 10), default=0)
    total_purchase = Column(DECIMAL(32, 10), default=0)
    app_event_add_to_cart = Column(DECIMAL(32, 10), default=0)
    total_app_event_add_to_cart = Column(DECIMAL(32, 10), default=0)
    total_app_event_add_to_cart_value = Column(DECIMAL(32, 10), default=0)
    checkout = Column(DECIMAL(32, 10), default=0)
    total_checkout = Column(DECIMAL(32, 10), default=0)
    total_checkout_value = Column(DECIMAL(32, 10), default=0)
    view_content = Column(DECIMAL(32, 10), default=0)
    total_view_content = Column(DECIMAL(32, 10), default=0)
    total_view_content_value = Column(DECIMAL(32, 10), default=0)
    total_landing_page_view = Column(DECIMAL(32, 10), default=0)

    # Other fields
    currency = Column(String(10))
    cash_spend = Column(DECIMAL(32, 10), default=0)
    voucher_spend = Column(DECIMAL(32, 10), default=0)
    raw_data = Column(JSONB)

    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        UniqueConstraint('ad_id', 'stat_time_hour', name='uq_ad_stat_hour'),
        Index('idx_tt_hourly_performance_advertiser_id', 'advertiser_id'),
        Index('idx_tt_hourly_performance_ad_id', 'ad_id'),
        Index('idx_tt_hourly_performance_stat_time', 'stat_time_hour'),
        Index('idx_tt_hourly_performance_advertiser_time', 'advertiser_id', 'stat_time_hour'),
        Index('idx_tt_hourly_performance_ad_time', 'ad_id', 'stat_time_hour'),
    )


class Creative(Base):
    """TikTok creative/asset table"""
    __tablename__ = 'tt_creatives'

    id = Column(BigInteger, primary_key=True)
    asset_id = Column(String(100), unique=True, nullable=False)
    ad_id = Column(String(100))
    advertiser_id = Column(String(100), nullable=False)
    type = Column(String(20))  # 'image' or 'video'
    asset_create_time = Column(TIMESTAMP)
    creative_body = Column(Text)
    land_page = Column(Text)
    image_url = Column(Text)
    video_url = Column(Text)
    raw_data = Column(JSONB)
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        Index('idx_tt_creatives_ad_id', 'ad_id'),
        Index('idx_tt_creatives_advertiser_id', 'advertiser_id'),
        Index('idx_tt_creatives_type', 'type'),
    )


class SyncTask(Base):
    """Data synchronization task table"""
    __tablename__ = 'tt_sync_tasks'

    id = Column(BigInteger, primary_key=True)
    task_id = Column(String(100), unique=True, nullable=False)
    task_type = Column(String(50), nullable=False)
    advertiser_id = Column(String(100), nullable=False)
    start_date = Column(Date)
    end_date = Column(Date)
    status = Column(String(20), default='pending')
    progress = Column(Integer, default=0)
    error_message = Column(Text)
    result_summary = Column(JSONB)
    started_at = Column(TIMESTAMP)
    completed_at = Column(TIMESTAMP)
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        Index('idx_tt_sync_tasks_advertiser_id', 'advertiser_id'),
        Index('idx_tt_sync_tasks_status', 'status'),
        Index('idx_tt_sync_tasks_task_type', 'task_type'),
        Index('idx_tt_sync_tasks_created_at', 'created_at'),
    )


class Changelog(Base):
    """TikTok operation changelog table"""
    __tablename__ = 'tt_changelogs'

    id = Column(BigInteger, primary_key=True)
    advertiser_id = Column(String(100), nullable=False)

    # Change log details
    log_time = Column(TIMESTAMP, nullable=False)
    log_object_type = Column(String(50))      # Campaign, Ad group, Ad
    object_id = Column(String(100))
    object_name = Column(String(500))          # Budget & Schedule, On/Off Status, Settings, etc.
    operator = Column(String(200))             # Operator email
    source = Column(String(100))               # Marketing API, TikTok Ads Manager, etc.
    app_id = Column(String(100))

    # Activity details (拆分为独立字段)
    action = Column(String(100))               # Change, Create, Delete
    detail_name = Column(String(200))          # Budget, Status, Name, etc.
    before_value = Column(Text)                # Value before change
    after_value = Column(Text)                 # Value after change
    activity_details_json = Column(JSONB)      # Original activity_details JSON

    # Metadata
    raw_data = Column(JSONB)
    created_at = Column(TIMESTAMP, server_default=func.now())

    __table_args__ = (
        Index('idx_tt_changelogs_advertiser_id', 'advertiser_id'),
        Index('idx_tt_changelogs_log_time', 'log_time'),
        Index('idx_tt_changelogs_object_type', 'log_object_type'),
        Index('idx_tt_changelogs_object_id', 'object_id'),
        Index('idx_tt_changelogs_advertiser_time', 'advertiser_id', 'log_time'),
        Index('idx_tt_changelogs_operator', 'operator'),
        Index('idx_tt_changelogs_action', 'action'),
        Index('idx_tt_changelogs_detail_name', 'detail_name'),
        # Unique constraint to avoid duplicates
        {'extend_existing': True}
    )


class ChangelogTask(Base):
    """Changelog download task tracking table"""
    __tablename__ = 'tt_changelog_tasks'

    id = Column(BigInteger, primary_key=True)
    advertiser_id = Column(String(100), nullable=False)

    # Task details
    task_id = Column(String(100), unique=True)
    request_id = Column(String(100))

    # Time range
    start_time = Column(TIMESTAMP, nullable=False)
    end_time = Column(TIMESTAMP, nullable=False)

    # Task status
    status = Column(String(50), default='PENDING')  # PENDING, PROCESSING, SUCCESS, FAILED
    file_name = Column(String(500))
    csv_content = Column(Text)  # Store raw CSV content

    # Statistics
    total_records = Column(Integer, default=0)
    synced_records = Column(Integer, default=0)
    failed_records = Column(Integer, default=0)

    # Error tracking
    error_message = Column(Text)

    # Timestamps
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    completed_at = Column(TIMESTAMP)

    __table_args__ = (
        Index('idx_tt_changelog_tasks_advertiser_id', 'advertiser_id'),
        Index('idx_tt_changelog_tasks_task_id', 'task_id'),
        Index('idx_tt_changelog_tasks_status', 'status'),
        Index('idx_tt_changelog_tasks_time_range', 'start_time', 'end_time'),
    )
