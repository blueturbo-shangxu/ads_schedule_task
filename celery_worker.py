"""
Celery Worker Startup Script

Usage:
    # Run worker only
    celery -A celery_worker worker --loglevel=info

    # Run beat scheduler only
    celery -A celery_worker beat --loglevel=info

    # Run both worker and beat together
    celery -A celery_worker worker --beat --loglevel=info
"""
from src.tasks.celery_app import celery_app

# Import tasks to register them - this is required for task discovery
from src.tasks import sync_tasks  # noqa: F401

# Expose celery_app for CLI usage
__all__ = ['celery_app']

if __name__ == '__main__':
    celery_app.start()
