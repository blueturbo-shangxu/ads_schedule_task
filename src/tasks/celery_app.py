"""Celery application configuration"""
from celery import Celery
from ..utils.config import config

# Get Celery configuration
celery_config = config.celery

# Create Celery app
celery_app = Celery('tiktok_ads')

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
    task_time_limit=3600,  # 1 hour max
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=100
)
