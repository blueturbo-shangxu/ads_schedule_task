"""Celery application configuration"""
from celery import Celery
from celery.schedules import crontab
from ..utils.config import config

# Get Celery configuration
celery_config = config.celery

# Create Celery app
celery_app = Celery(
    'tiktok_ads',
    include=['src.tasks.sync_tasks']  # Include task modules
)

# Configure Celery
celery_app.conf.update(
    broker_url=f"redis://:{config.redis['password']}@{config.redis['host']}:{config.redis['port']}/{config.redis['db']}",
    result_backend=f"redis://:{config.redis['password']}@{config.redis['host']}:{config.redis['port']}/{config.redis['db']}",
    task_serializer=celery_config.get('task_serializer', 'json'),
    result_serializer=celery_config.get('result_serializer', 'json'),
    accept_content=celery_config.get('accept_content', ['json']),
    timezone=celery_config.get('timezone', 'Asia/Shanghai'),
    enable_utc=celery_config.get('enable_utc', True),
    task_track_started=True,
    task_time_limit=7200,  # 2 hours max for daily tasks
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=50,
    # Beat scheduler configuration for daily tasks
    beat_schedule={
        # Task 1: Update advertiser list daily at 01:00
        'daily-update-advertiser-list': {
            'task': 'tasks.daily_update_advertiser_list',
            'schedule': crontab(hour=1, minute=0),
        },
        # Task 2: Sync ad data daily at 02:00
        'daily-sync-advertiser-data': {
            'task': 'tasks.daily_sync_advertiser_data',
            'schedule': crontab(hour=2, minute=0),
        },
        # Task 3: Sync changelog daily at 00:30 (for the day before yesterday)
        'daily-sync-changelog': {
            'task': 'tasks.daily_sync_changelog',
            'schedule': crontab(hour=0, minute=30),
        },
        # Task 4: Sync hourly performance data every hour (for last 3 hours)
        'hourly-sync-performance-data': {
            'task': 'tasks.hourly_sync_performance_data',
            'schedule': crontab(minute=0),  # Every hour at :00
        },
        # Task 5: Sync daily performance data at 03:00 (for yesterday, 24 hours in 2 requests)
        'daily-sync-performance-data': {
            'task': 'tasks.daily_sync_performance_data',
            'schedule': crontab(hour=3, minute=0),
        },
    },
)
