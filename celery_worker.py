"""
Celery Worker Startup Script

Usage:
    celery -A celery_worker.celery_app worker --loglevel=info
"""
from src.tasks.celery_app import celery_app

# Import tasks to register them
from src.tasks import sync_tasks

if __name__ == '__main__':
    celery_app.start()
