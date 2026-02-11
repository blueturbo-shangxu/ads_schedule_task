"""Celery tasks for data synchronization"""
import uuid
from datetime import datetime
from celery import Task
from .celery_app import celery_app
from ..models.database import db
from ..models.models import SyncTask, AuthToken
from ..services.auth_service import AuthService
from ..services.data_sync_service import DataSyncService
from ..services.performance_service import PerformanceService
from ..utils.logger import logger
from ..utils.helpers import get_current_utc_time


class DatabaseTask(Task):
    """Base task with database session management"""

    def __call__(self, *args, **kwargs):
        """Execute task with database session"""
        return self.run(*args, **kwargs)


@celery_app.task(base=DatabaseTask, bind=True, name='tasks.sync_advertiser_data')
def sync_advertiser_data(self, advertiser_id: str):
    """
    Async task to sync all data for an advertiser

    Args:
        advertiser_id: Advertiser ID

    Returns:
        Task result with sync summary
    """
    task_id = self.request.id or str(uuid.uuid4())

    with db.session_scope() as session:
        try:
            # Create task record
            sync_task = SyncTask(
                task_id=task_id,
                task_type='advertiser_sync',
                advertiser_id=advertiser_id,
                status='running',
                started_at=get_current_utc_time()
            )
            session.add(sync_task)
            session.commit()

            logger.info(f"Starting advertiser sync task {task_id} for {advertiser_id}")

            # Get access token
            auth_service = AuthService(session)
            access_token = auth_service.get_access_token_for_advertiser(advertiser_id)

            if not access_token:
                raise Exception(f"No active access token found for advertiser {advertiser_id}")

            # Initialize data sync service
            sync_service = DataSyncService(session, access_token)

            # Sync advertiser info
            logger.info(f"Syncing advertiser info for {advertiser_id}")
            advertiser_result = sync_service.sync_advertiser_info([advertiser_id])

            # Sync all data
            logger.info(f"Syncing all data for {advertiser_id}")
            sync_result = sync_service.sync_all_for_advertiser(advertiser_id)

            # Update task record
            sync_task.status = 'completed'
            sync_task.progress = 100
            sync_task.completed_at = get_current_utc_time()
            sync_task.result_summary = {
                'advertiser_info': advertiser_result,
                'sync_result': sync_result
            }
            session.commit()

            logger.info(f"Advertiser sync task {task_id} completed successfully")

            return {
                'task_id': task_id,
                'status': 'completed',
                'advertiser_id': advertiser_id,
                'result': sync_task.result_summary
            }

        except Exception as e:
            logger.error(f"Advertiser sync task {task_id} failed: {e}")

            # Update task record with error
            sync_task = session.query(SyncTask).filter_by(task_id=task_id).first()
            if sync_task:
                sync_task.status = 'failed'
                sync_task.error_message = str(e)
                sync_task.completed_at = get_current_utc_time()
                session.commit()

            raise


@celery_app.task(base=DatabaseTask, bind=True, name='tasks.sync_performance_data')
def sync_performance_data(
    self,
    advertiser_id: str,
    start_datetime: str,
    end_datetime: str
):
    """
    Async task to sync performance data for an advertiser

    Args:
        advertiser_id: Advertiser ID
        start_datetime: Start datetime (YYYY-MM-DD HH:00:00)
        end_datetime: End datetime (YYYY-MM-DD HH:00:00)

    Returns:
        Task result with sync summary
    """
    task_id = self.request.id or str(uuid.uuid4())

    with db.session_scope() as session:
        try:
            # Create task record
            start_date = start_datetime.split(' ')[0]
            end_date = end_datetime.split(' ')[0]

            sync_task = SyncTask(
                task_id=task_id,
                task_type='performance_sync',
                advertiser_id=advertiser_id,
                start_date=datetime.strptime(start_date, '%Y-%m-%d').date(),
                end_date=datetime.strptime(end_date, '%Y-%m-%d').date(),
                status='running',
                started_at=get_current_utc_time()
            )
            session.add(sync_task)
            session.commit()

            logger.info(
                f"Starting performance sync task {task_id} for {advertiser_id} "
                f"from {start_datetime} to {end_datetime}"
            )

            # Get access token
            auth_service = AuthService(session)
            access_token = auth_service.get_access_token_for_advertiser(advertiser_id)

            if not access_token:
                raise Exception(f"No active access token found for advertiser {advertiser_id}")

            # Initialize performance service
            perf_service = PerformanceService(session, access_token)

            # Sync performance data
            sync_result = perf_service.sync_hourly_performance(
                advertiser_id=advertiser_id,
                start_datetime=start_datetime,
                end_datetime=end_datetime
            )

            # Update task record
            sync_task.status = 'completed'
            sync_task.progress = 100
            sync_task.completed_at = get_current_utc_time()
            sync_task.result_summary = sync_result
            session.commit()

            logger.info(f"Performance sync task {task_id} completed successfully")

            return {
                'task_id': task_id,
                'status': 'completed',
                'advertiser_id': advertiser_id,
                'time_range': {
                    'start': start_datetime,
                    'end': end_datetime
                },
                'result': sync_result
            }

        except Exception as e:
            logger.error(f"Performance sync task {task_id} failed: {e}")

            # Update task record with error
            sync_task = session.query(SyncTask).filter_by(task_id=task_id).first()
            if sync_task:
                sync_task.status = 'failed'
                sync_task.error_message = str(e)
                sync_task.completed_at = get_current_utc_time()
                session.commit()

            raise


@celery_app.task(name='tasks.get_task_status')
def get_task_status(task_id: str):
    """
    Get status of a sync task

    Args:
        task_id: Task ID

    Returns:
        Task status information
    """
    with db.session_scope() as session:
        sync_task = session.query(SyncTask).filter_by(task_id=task_id).first()

        if not sync_task:
            return {
                'task_id': task_id,
                'status': 'not_found',
                'error': 'Task not found'
            }

        return {
            'task_id': sync_task.task_id,
            'task_type': sync_task.task_type,
            'advertiser_id': sync_task.advertiser_id,
            'status': sync_task.status,
            'progress': sync_task.progress,
            'error_message': sync_task.error_message,
            'result_summary': sync_task.result_summary,
            'started_at': sync_task.started_at.isoformat() if sync_task.started_at else None,
            'completed_at': sync_task.completed_at.isoformat() if sync_task.completed_at else None,
            'created_at': sync_task.created_at.isoformat() if sync_task.created_at else None
        }


@celery_app.task(base=DatabaseTask, bind=True, name='tasks.sync_hourly_changelog')
def sync_hourly_changelog(self, advertiser_id: str):
    """
    Hourly task to sync changelog for the last hour

    This task should be scheduled to run every hour.

    Args:
        advertiser_id: Advertiser ID

    Returns:
        Sync result summary
    """
    task_id = self.request.id or str(uuid.uuid4())

    with db.session_scope() as session:
        try:
            logger.info(f"Starting hourly changelog sync task {task_id} for {advertiser_id}")

            # Get access token
            token_record = session.query(AuthToken).filter(
                AuthToken.advertiser_ids.contains([advertiser_id]),
                AuthToken.is_active == True
            ).first()

            if not token_record:
                raise ValueError(f"No active access token found for advertiser {advertiser_id}")

            # Import here to avoid circular import
            from ..services.changelog_service import ChangelogSyncService

            # Initialize service
            service = ChangelogSyncService(session, token_record.access_token)

            # Sync last hour
            result = service.sync_last_hour(advertiser_id)

            logger.info(
                f"Hourly changelog sync task {task_id} completed: "
                f"{result['synced_count']} synced, {result['failed_count']} failed"
            )

            return {
                'task_id': task_id,
                'status': 'completed',
                'advertiser_id': advertiser_id,
                'result': result
            }

        except Exception as e:
            logger.error(f"Hourly changelog sync task {task_id} failed: {e}")
            raise


@celery_app.task(base=DatabaseTask, bind=True, name='tasks.sync_changelog_task')
def sync_changelog_task(self, advertiser_id: str, start_time: str, end_time: str):
    """
    Async task to sync changelog for a specific time range

    Args:
        advertiser_id: Advertiser ID
        start_time: Start time string (YYYY-MM-DD HH:MM:SS)
        end_time: End time string (YYYY-MM-DD HH:MM:SS)

    Returns:
        Task result with sync summary
    """
    task_id = self.request.id or str(uuid.uuid4())

    with db.session_scope() as session:
        try:
            logger.info(
                f"Starting changelog sync task {task_id} for {advertiser_id} "
                f"from {start_time} to {end_time}"
            )

            # Get access token
            token_record = session.query(AuthToken).filter(
                AuthToken.advertiser_ids.contains([advertiser_id]),
                AuthToken.is_active == True
            ).first()

            if not token_record:
                raise ValueError(f"No active access token found for advertiser {advertiser_id}")

            # Import here to avoid circular import
            from ..services.changelog_service import ChangelogSyncService
            from datetime import datetime

            # Initialize service
            service = ChangelogSyncService(session, token_record.access_token)

            # Parse datetime
            start_dt = datetime.strptime(start_time, '%Y-%m-%d %H:%M:%S')
            end_dt = datetime.strptime(end_time, '%Y-%m-%d %H:%M:%S')

            # Create and execute sync task
            task_result = service.create_sync_task(advertiser_id, start_dt, end_dt)
            api_task_id = task_result['task_id']

            # Wait and download
            import time
            max_wait_time = 300  # 5 minutes
            wait_interval = 10   # 10 seconds
            elapsed_time = 0

            while elapsed_time < max_wait_time:
                status_result = service.check_task_status(api_task_id)
                status = status_result['status']

                if status == 'SUCCESS':
                    logger.info(f"API task {api_task_id} completed successfully")
                    break
                elif status == 'FAILED':
                    raise Exception(f"API task {api_task_id} failed")
                else:
                    logger.info(f"API task {api_task_id} status: {status}, waiting...")
                    time.sleep(wait_interval)
                    elapsed_time += wait_interval

            if elapsed_time >= max_wait_time:
                raise Exception(f"API task {api_task_id} timeout after {max_wait_time}s")

            # Download and sync
            sync_result = service.download_and_sync(api_task_id)

            logger.info(
                f"Changelog sync task {task_id} completed: "
                f"{sync_result['synced_count']} synced, {sync_result['failed_count']} failed"
            )

            return {
                'task_id': task_id,
                'status': 'completed',
                'advertiser_id': advertiser_id,
                'result': sync_result
            }

        except Exception as e:
            logger.error(f"Changelog sync task {task_id} failed: {e}")
            raise
