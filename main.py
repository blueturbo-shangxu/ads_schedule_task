"""
TikTok Ads Data Sync System - Main Entry Point

Usage:
    python main.py                  # Start FastAPI server
    python main.py --celery        # Start Celery worker
"""
import sys
import argparse
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))


def start_server():
    """Start FastAPI server"""
    import uvicorn
    from src.utils.config import config

    # Disable reload in WSL/mounted filesystem to avoid watchfiles errors
    uvicorn.run(
        "src.app:app",
        host=config.app.get('host', '0.0.0.0'),
        port=config.app.get('port', 8000),
        reload=False,  # Disabled for WSL compatibility
        log_level="info"
    )


def start_celery_worker():
    """Start Celery worker"""
    from celery.bin import worker
    from src.tasks.celery_app import celery_app
    # Import tasks to register them
    from src.tasks import sync_tasks  # noqa: F401

    worker_instance = worker.worker(app=celery_app)
    options = {
        'loglevel': 'INFO',
        'traceback': True,
    }
    worker_instance.run(**options)


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='TikTok Ads Data Sync System')
    parser.add_argument(
        '--celery',
        action='store_true',
        help='Start Celery worker instead of FastAPI server'
    )

    args = parser.parse_args()

    if args.celery:
        print("Starting Celery worker...")
        start_celery_worker()
    else:
        print("Starting FastAPI server...")
        start_server()


if __name__ == "__main__":
    main()
