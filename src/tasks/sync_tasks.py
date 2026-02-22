"""Celery tasks for data synchronization"""
import uuid
import time
from datetime import datetime, timedelta
from celery import Task
from .celery_app import celery_app
from ..models.database import db
from ..models.models import SyncTask, AuthToken, Advertiser
from ..services.auth_service import AuthService
from ..services.data_sync_service import DataSyncService
from ..services.performance_service import PerformanceService
from ..services.changelog_service import ChangelogSyncService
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


# =============================================================================
# Daily Scheduled Tasks
# =============================================================================

@celery_app.task(base=DatabaseTask, bind=True, name='tasks.daily_update_advertiser_list')
def daily_update_advertiser_list(self):
    """
    Task 1: Daily update of advertiser list for all active tokens

    This task:
    1. Queries all active tokens from tt_auth_tokens
    2. For each token, calls TikTok API to get authorized advertiser IDs
    3. Updates tt_auth_tokens.advertiser_ids with the fresh list
    4. Syncs advertiser info to tt_advertisers table
    5. If token is expired, marks it as inactive

    Schedule: Daily at 01:00

    Returns:
        dict: Summary of the update operation
    """
    task_id = self.request.id or str(uuid.uuid4())
    logger.info(f"[Task {task_id}] Starting daily advertiser list update")

    results = {
        'task_id': task_id,
        'task_type': 'daily_update_advertiser_list',
        'started_at': datetime.now().isoformat(),
        'tokens_processed': 0,
        'tokens_expired': 0,
        'total_advertisers': 0,
        'errors': []
    }

    with db.session_scope() as session:
        try:
            # Get all active tokens
            active_tokens = session.query(AuthToken).filter(
                AuthToken.is_active == True
            ).all()

            logger.info(f"[Task {task_id}] Found {len(active_tokens)} active tokens")

            for token in active_tokens:
                try:
                    logger.info(
                        f"[Task {task_id}] Processing token for user: {token.display_name} "
                        f"(user_id: {token.user_id})"
                    )

                    # Initialize data sync service with this token
                    sync_service = DataSyncService(session, token.access_token)

                    # Update advertiser list
                    update_result = sync_service.update_advertiser_list_for_token()

                    # Check if token was marked as expired
                    if update_result.get('token_expired'):
                        results['tokens_expired'] += 1
                        logger.warning(
                            f"[Task {task_id}] Token for user {token.display_name} "
                            f"is expired and has been marked as inactive"
                        )
                    else:
                        results['tokens_processed'] += 1
                        results['total_advertisers'] += update_result.get('advertiser_count', 0)

                        logger.info(
                            f"[Task {task_id}] Token processed: {update_result.get('advertiser_count', 0)} "
                            f"advertisers found"
                        )

                except Exception as e:
                    error_msg = f"Error processing token {token.id}: {str(e)}"
                    logger.error(f"[Task {task_id}] {error_msg}")
                    results['errors'].append(error_msg)
                    continue

            results['completed_at'] = datetime.now().isoformat()
            results['success'] = True

            logger.info(
                f"[Task {task_id}] Daily advertiser list update completed: "
                f"{results['tokens_processed']} tokens processed, "
                f"{results['tokens_expired']} tokens expired, "
                f"{results['total_advertisers']} total advertisers"
            )

            return results

        except Exception as e:
            logger.error(f"[Task {task_id}] Daily advertiser list update failed: {e}")
            results['success'] = False
            results['error'] = str(e)
            raise


@celery_app.task(base=DatabaseTask, bind=True, name='tasks.daily_sync_advertiser_data')
def daily_sync_advertiser_data(self):
    """
    Task 2: Daily sync of ad and campaign data for advertisers with sync_enabled=True

    This task:
    1. Queries advertisers with sync_enabled=True from tt_advertisers
    2. For each advertiser, syncs campaigns, ad groups, ads, and creatives
    3. Records sync task status in tt_sync_tasks

    Schedule: Daily at 02:00

    Returns:
        dict: Summary of the sync operation
    """
    task_id = self.request.id or str(uuid.uuid4())
    logger.info(f"[Task {task_id}] Starting daily advertiser data sync")

    results = {
        'task_id': task_id,
        'task_type': 'daily_sync_advertiser_data',
        'started_at': datetime.now().isoformat(),
        'advertisers_processed': 0,
        'advertisers_skipped': 0,
        'sync_results': [],
        'errors': []
    }

    with db.session_scope() as session:
        try:
            # Get all advertisers with sync_enabled=True
            sync_enabled_advertisers = session.query(Advertiser).filter(
                Advertiser.sync_enabled == True
            ).all()

            sync_enabled_ids = {adv.advertiser_id for adv in sync_enabled_advertisers}

            logger.info(
                f"[Task {task_id}] Found {len(sync_enabled_ids)} advertisers with sync_enabled=True"
            )

            if not sync_enabled_ids:
                logger.warning(f"[Task {task_id}] No advertisers marked for sync")
                results['completed_at'] = datetime.now().isoformat()
                results['success'] = True
                results['message'] = 'No advertisers marked for sync (sync_enabled=True)'
                return results

            # Get all active tokens with their advertiser IDs
            active_tokens = session.query(AuthToken).filter(
                AuthToken.is_active == True,
                AuthToken.advertiser_ids.isnot(None)
            ).all()

            # Collect advertiser IDs that are both in token and marked for sync
            advertiser_token_map = {}
            for token in active_tokens:
                if token.advertiser_ids:
                    for adv_id in token.advertiser_ids:
                        # Only include advertisers with sync_enabled=True
                        if adv_id in sync_enabled_ids and adv_id not in advertiser_token_map:
                            advertiser_token_map[adv_id] = token.access_token

            # Count skipped advertisers (in token but not marked for sync)
            all_token_advertisers = set()
            for token in active_tokens:
                if token.advertiser_ids:
                    all_token_advertisers.update(token.advertiser_ids)
            results['advertisers_skipped'] = len(all_token_advertisers - sync_enabled_ids)

            logger.info(
                f"[Task {task_id}] Will sync {len(advertiser_token_map)} advertisers, "
                f"skipped {results['advertisers_skipped']} (sync_enabled=False)"
            )

            for advertiser_id, access_token in advertiser_token_map.items():
                try:
                    logger.info(f"[Task {task_id}] Syncing data for advertiser {advertiser_id}")

                    # Create sync task record
                    sync_task = SyncTask(
                        task_id=f"{task_id}_{advertiser_id}",
                        task_type='daily_advertiser_sync',
                        advertiser_id=advertiser_id,
                        status='running',
                        started_at=get_current_utc_time()
                    )
                    session.add(sync_task)
                    session.commit()

                    # Initialize data sync service
                    sync_service = DataSyncService(session, access_token)

                    # Sync all data for this advertiser
                    sync_result = sync_service.sync_all_for_advertiser(advertiser_id)

                    # Update sync task record
                    sync_task.status = 'completed' if sync_result.get('success') else 'failed'
                    sync_task.progress = 100
                    sync_task.completed_at = get_current_utc_time()
                    sync_task.result_summary = sync_result
                    session.commit()

                    results['advertisers_processed'] += 1
                    results['sync_results'].append({
                        'advertiser_id': advertiser_id,
                        'success': sync_result.get('success', False),
                        'campaigns': sync_result.get('campaigns', {}).get('synced_count', 0),
                        'adgroups': sync_result.get('adgroups', {}).get('synced_count', 0),
                        'ads': sync_result.get('ads', {}).get('synced_count', 0),
                        'creatives': sync_result.get('creatives', {}).get('synced_count', 0)
                    })

                    logger.info(
                        f"[Task {task_id}] Advertiser {advertiser_id} synced: "
                        f"campaigns={sync_result.get('campaigns', {}).get('synced_count', 0)}, "
                        f"adgroups={sync_result.get('adgroups', {}).get('synced_count', 0)}, "
                        f"ads={sync_result.get('ads', {}).get('synced_count', 0)}, "
                        f"creatives={sync_result.get('creatives', {}).get('synced_count', 0)}"
                    )

                except Exception as e:
                    error_msg = f"Error syncing advertiser {advertiser_id}: {str(e)}"
                    logger.error(f"[Task {task_id}] {error_msg}")
                    results['errors'].append(error_msg)

                    # Update sync task record with error
                    try:
                        sync_task = session.query(SyncTask).filter_by(
                            task_id=f"{task_id}_{advertiser_id}"
                        ).first()
                        if sync_task:
                            sync_task.status = 'failed'
                            sync_task.error_message = str(e)
                            sync_task.completed_at = get_current_utc_time()
                            session.commit()
                    except Exception:
                        pass

                    continue

            results['completed_at'] = datetime.now().isoformat()
            results['success'] = True

            logger.info(
                f"[Task {task_id}] Daily advertiser data sync completed: "
                f"{results['advertisers_processed']} advertisers processed"
            )

            return results

        except Exception as e:
            logger.error(f"[Task {task_id}] Daily advertiser data sync failed: {e}")
            results['success'] = False
            results['error'] = str(e)
            raise


@celery_app.task(base=DatabaseTask, bind=True, name='tasks.daily_sync_changelog')
def daily_sync_changelog(self):
    """
    Task 3: Daily sync of changelog for advertisers with sync_enabled=True

    This task:
    1. Calculates the date range (the day before yesterday, 00:00:00 to yesterday 00:00:00)
    2. For each advertiser with sync_enabled=True, syncs changelog data
    3. Records sync results

    Note: We sync the day before yesterday to ensure all data is available.

    Schedule: Daily at 00:30

    Returns:
        dict: Summary of the changelog sync operation
    """
    task_id = self.request.id or str(uuid.uuid4())
    logger.info(f"[Task {task_id}] Starting daily changelog sync")

    # Calculate date range (the day before yesterday)
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    end_time = today - timedelta(days=1)  # Yesterday 00:00:00
    start_time = end_time - timedelta(days=1)  # Day before yesterday 00:00:00

    logger.info(
        f"[Task {task_id}] Changelog date range: {start_time} to {end_time}"
    )

    results = {
        'task_id': task_id,
        'task_type': 'daily_sync_changelog',
        'started_at': datetime.now().isoformat(),
        'date_range': {
            'start': start_time.isoformat(),
            'end': end_time.isoformat()
        },
        'advertisers_processed': 0,
        'advertisers_failed': 0,
        'advertisers_skipped': 0,
        'total_records_synced': 0,
        'sync_results': [],
        'errors': []
    }

    with db.session_scope() as session:
        try:
            # Get all advertisers with sync_enabled=True
            sync_enabled_advertisers = session.query(Advertiser).filter(
                Advertiser.sync_enabled == True
            ).all()

            sync_enabled_ids = {adv.advertiser_id for adv in sync_enabled_advertisers}

            logger.info(
                f"[Task {task_id}] Found {len(sync_enabled_ids)} advertisers with sync_enabled=True"
            )

            if not sync_enabled_ids:
                logger.warning(f"[Task {task_id}] No advertisers marked for sync")
                results['completed_at'] = datetime.now().isoformat()
                results['success'] = True
                results['message'] = 'No advertisers marked for sync (sync_enabled=True)'
                return results

            # Get all active tokens with their advertiser IDs
            active_tokens = session.query(AuthToken).filter(
                AuthToken.is_active == True,
                AuthToken.advertiser_ids.isnot(None)
            ).all()

            # Collect advertiser IDs that are both in token and marked for sync
            advertiser_token_map = {}
            for token in active_tokens:
                if token.advertiser_ids:
                    for adv_id in token.advertiser_ids:
                        # Only include advertisers with sync_enabled=True
                        if adv_id in sync_enabled_ids and adv_id not in advertiser_token_map:
                            advertiser_token_map[adv_id] = token.access_token

            # Count skipped advertisers
            all_token_advertisers = set()
            for token in active_tokens:
                if token.advertiser_ids:
                    all_token_advertisers.update(token.advertiser_ids)
            results['advertisers_skipped'] = len(all_token_advertisers - sync_enabled_ids)

            logger.info(
                f"[Task {task_id}] Will sync changelog for {len(advertiser_token_map)} advertisers, "
                f"skipped {results['advertisers_skipped']} (sync_enabled=False)"
            )

            for advertiser_id, access_token in advertiser_token_map.items():
                try:
                    logger.info(
                        f"[Task {task_id}] Starting changelog sync for advertiser {advertiser_id}"
                    )

                    # Initialize changelog service
                    changelog_service = ChangelogSyncService(session, access_token)

                    # Use the new sync_changelog method
                    sync_result = changelog_service.sync_changelog(
                        advertiser_id=advertiser_id,
                        start_time=start_time,
                        end_time=end_time
                    )

                    # Record results based on success/failure
                    if sync_result.get('success'):
                        results['advertisers_processed'] += 1
                        results['total_records_synced'] += sync_result.get('synced_count', 0)

                        logger.info(
                            f"[Task {task_id}][{advertiser_id}] Changelog sync completed: "
                            f"{sync_result.get('synced_count', 0)} records synced, "
                            f"{sync_result.get('failed_count', 0)} failed"
                        )
                    else:
                        results['advertisers_failed'] += 1
                        error_msg = (
                            f"Advertiser {advertiser_id} changelog sync failed: "
                            f"status={sync_result.get('status')}, error={sync_result.get('error')}"
                        )
                        results['errors'].append(error_msg)
                        logger.warning(f"[Task {task_id}] {error_msg}")

                    results['sync_results'].append({
                        'advertiser_id': advertiser_id,
                        'success': sync_result.get('success', False),
                        'status': sync_result.get('status'),
                        'total_records': sync_result.get('total_records', 0),
                        'synced_count': sync_result.get('synced_count', 0),
                        'failed_count': sync_result.get('failed_count', 0),
                        'error': sync_result.get('error')
                    })

                except Exception as e:
                    error_msg = f"Error syncing changelog for advertiser {advertiser_id}: {str(e)}"
                    logger.error(f"[Task {task_id}] {error_msg}")
                    results['errors'].append(error_msg)
                    results['advertisers_failed'] += 1
                    continue

            results['completed_at'] = datetime.now().isoformat()
            results['success'] = True

            logger.info(
                f"[Task {task_id}] Daily changelog sync completed: "
                f"{results['advertisers_processed']} advertisers processed, "
                f"{results['advertisers_failed']} failed, "
                f"{results['total_records_synced']} total records synced"
            )

            return results

        except Exception as e:
            logger.error(f"[Task {task_id}] Daily changelog sync failed: {e}")
            results['success'] = False
            results['error'] = str(e)
            raise


@celery_app.task(base=DatabaseTask, bind=True, name='tasks.hourly_sync_performance_data')
def hourly_sync_performance_data(self):
    """
    Task 4: Hourly sync of performance data for advertisers with sync_enabled=True

    This task:
    1. Queries advertisers with sync_enabled=True from tt_advertisers
    2. Calculates the time range: last 3 hours (from 3 hours ago to now)
       - Example: If now is 14:00, sync data from 11:00:00 to 14:00:00
    3. For each advertiser, syncs hourly performance data
    4. Records sync task status in tt_sync_tasks

    Schedule: Every hour at :00 (e.g., 00:00, 01:00, 02:00, etc.)

    Note: Each sync covers 3 hours of data, within TikTok API's 12-hour limit.

    Returns:
        dict: Summary of the sync operation
    """
    task_id = self.request.id or str(uuid.uuid4())
    logger.info(f"[Task {task_id}] Starting hourly performance data sync")

    # Calculate time range: last 3 hours
    now = datetime.now()
    # Round down to the hour
    end_time = now.replace(minute=0, second=0, microsecond=0)
    start_time = end_time - timedelta(hours=3)

    start_datetime = start_time.strftime('%Y-%m-%d %H:%M:%S')
    end_datetime = end_time.strftime('%Y-%m-%d %H:%M:%S')

    logger.info(
        f"[Task {task_id}] Performance data time range: {start_datetime} to {end_datetime} "
        f"(3 hours of data)"
    )

    results = {
        'task_id': task_id,
        'task_type': 'hourly_sync_performance_data',
        'started_at': datetime.now().isoformat(),
        'time_range': {
            'start': start_datetime,
            'end': end_datetime,
            'description': 'Last 3 hours'
        },
        'advertisers_processed': 0,
        'advertisers_failed': 0,
        'advertisers_skipped': 0,
        'total_records_synced': 0,
        'sync_results': [],
        'errors': []
    }

    with db.session_scope() as session:
        try:
            # Get all advertisers with sync_enabled=True
            sync_enabled_advertisers = session.query(Advertiser).filter(
                Advertiser.sync_enabled == True
            ).all()

            sync_enabled_ids = {adv.advertiser_id for adv in sync_enabled_advertisers}

            logger.info(
                f"[Task {task_id}] Found {len(sync_enabled_ids)} advertisers with sync_enabled=True"
            )

            if not sync_enabled_ids:
                logger.warning(f"[Task {task_id}] No advertisers marked for sync")
                results['completed_at'] = datetime.now().isoformat()
                results['success'] = True
                results['message'] = 'No advertisers marked for sync (sync_enabled=True)'
                return results

            # Get all active tokens with their advertiser IDs
            active_tokens = session.query(AuthToken).filter(
                AuthToken.is_active == True,
                AuthToken.advertiser_ids.isnot(None)
            ).all()

            # Collect advertiser IDs that are both in token and marked for sync
            advertiser_token_map = {}
            for token in active_tokens:
                if token.advertiser_ids:
                    for adv_id in token.advertiser_ids:
                        # Only include advertisers with sync_enabled=True
                        if adv_id in sync_enabled_ids and adv_id not in advertiser_token_map:
                            advertiser_token_map[adv_id] = token.access_token

            # Count skipped advertisers
            all_token_advertisers = set()
            for token in active_tokens:
                if token.advertiser_ids:
                    all_token_advertisers.update(token.advertiser_ids)
            results['advertisers_skipped'] = len(all_token_advertisers - sync_enabled_ids)

            logger.info(
                f"[Task {task_id}] Will sync performance data for {len(advertiser_token_map)} advertisers, "
                f"skipped {results['advertisers_skipped']} (sync_enabled=False)"
            )

            for advertiser_id, access_token in advertiser_token_map.items():
                try:
                    logger.info(
                        f"[Task {task_id}] Starting performance data sync for advertiser {advertiser_id}"
                    )

                    # Create sync task record
                    sync_task = SyncTask(
                        task_id=f"{task_id}_{advertiser_id}",
                        task_type='hourly_performance_sync',
                        advertiser_id=advertiser_id,
                        start_date=start_time.date(),
                        end_date=end_time.date(),
                        status='running',
                        started_at=get_current_utc_time()
                    )
                    session.add(sync_task)
                    session.commit()

                    # Initialize performance service
                    perf_service = PerformanceService(session, access_token)

                    # Sync hourly performance data for the last 3 hours
                    sync_result = perf_service.sync_hourly_performance(
                        advertiser_id=advertiser_id,
                        start_datetime=start_datetime,
                        end_datetime=end_datetime
                    )

                    # Update sync task record
                    sync_task.status = 'completed' if sync_result.get('success') else 'failed'
                    sync_task.progress = 100
                    sync_task.completed_at = get_current_utc_time()
                    sync_task.result_summary = sync_result
                    session.commit()

                    results['advertisers_processed'] += 1
                    results['total_records_synced'] += sync_result.get('synced_count', 0)
                    results['sync_results'].append({
                        'advertiser_id': advertiser_id,
                        'success': sync_result.get('success', False),
                        'synced_count': sync_result.get('synced_count', 0),
                        'failed_count': sync_result.get('failed_count', 0),
                        'total_records': sync_result.get('total_records', 0)
                    })

                    logger.info(
                        f"[Task {task_id}] Advertiser {advertiser_id} performance data synced: "
                        f"{sync_result.get('synced_count', 0)} records"
                    )

                except Exception as e:
                    error_msg = f"Error syncing performance data for advertiser {advertiser_id}: {str(e)}"
                    logger.error(f"[Task {task_id}] {error_msg}")
                    results['errors'].append(error_msg)
                    results['advertisers_failed'] += 1

                    # Update sync task record with error
                    try:
                        sync_task = session.query(SyncTask).filter_by(
                            task_id=f"{task_id}_{advertiser_id}"
                        ).first()
                        if sync_task:
                            sync_task.status = 'failed'
                            sync_task.error_message = str(e)
                            sync_task.completed_at = get_current_utc_time()
                            session.commit()
                    except Exception:
                        pass

                    continue

            results['completed_at'] = datetime.now().isoformat()
            results['success'] = True

            logger.info(
                f"[Task {task_id}] Hourly performance data sync completed: "
                f"{results['advertisers_processed']} advertisers processed, "
                f"{results['advertisers_failed']} failed, "
                f"{results['total_records_synced']} total records synced"
            )

            return results

        except Exception as e:
            logger.error(f"[Task {task_id}] Hourly performance data sync failed: {e}")
            results['success'] = False
            results['error'] = str(e)
            raise


@celery_app.task(base=DatabaseTask, bind=True, name='tasks.daily_sync_performance_data')
def daily_sync_performance_data(self):
    """
    Task 5: Daily sync of performance data for advertisers with sync_enabled=True

    This task:
    1. Queries advertisers with sync_enabled=True from tt_advertisers
    2. Syncs yesterday's full 24 hours of data in 2 requests (to comply with 12-hour API limit):
       - Request 1: Yesterday 00:00:00 to 12:00:00 (12 hours)
       - Request 2: Yesterday 12:00:00 to 00:00:00 (12 hours)
    3. Records sync task status in tt_sync_tasks

    Schedule: Daily at 03:00

    Note: This ensures complete data for the previous day, complementing hourly syncs.

    Returns:
        dict: Summary of the sync operation
    """
    task_id = self.request.id or str(uuid.uuid4())
    logger.info(f"[Task {task_id}] Starting daily performance data sync")

    # Calculate yesterday's date range
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    yesterday_start = today - timedelta(days=1)  # Yesterday 00:00:00
    yesterday_noon = yesterday_start + timedelta(hours=12)  # Yesterday 12:00:00
    yesterday_end = today  # Today 00:00:00

    logger.info(
        f"[Task {task_id}] Will sync yesterday's data in 2 requests:\n"
        f"  Request 1: {yesterday_start.strftime('%Y-%m-%d %H:%M:%S')} to {yesterday_noon.strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"  Request 2: {yesterday_noon.strftime('%Y-%m-%d %H:%M:%S')} to {yesterday_end.strftime('%Y-%m-%d %H:%M:%S')}"
    )

    results = {
        'task_id': task_id,
        'task_type': 'daily_sync_performance_data',
        'started_at': datetime.now().isoformat(),
        'date_range': {
            'start': yesterday_start.strftime('%Y-%m-%d %H:%M:%S'),
            'end': yesterday_end.strftime('%Y-%m-%d %H:%M:%S'),
            'description': "Yesterday's full 24 hours in 2 requests"
        },
        'advertisers_processed': 0,
        'advertisers_failed': 0,
        'advertisers_skipped': 0,
        'total_records_synced': 0,
        'sync_results': [],
        'errors': []
    }

    with db.session_scope() as session:
        try:
            # Get all advertisers with sync_enabled=True
            sync_enabled_advertisers = session.query(Advertiser).filter(
                Advertiser.sync_enabled == True
            ).all()

            sync_enabled_ids = {adv.advertiser_id for adv in sync_enabled_advertisers}

            logger.info(
                f"[Task {task_id}] Found {len(sync_enabled_ids)} advertisers with sync_enabled=True"
            )

            if not sync_enabled_ids:
                logger.warning(f"[Task {task_id}] No advertisers marked for sync")
                results['completed_at'] = datetime.now().isoformat()
                results['success'] = True
                results['message'] = 'No advertisers marked for sync (sync_enabled=True)'
                return results

            # Get all active tokens with their advertiser IDs
            active_tokens = session.query(AuthToken).filter(
                AuthToken.is_active == True,
                AuthToken.advertiser_ids.isnot(None)
            ).all()

            # Collect advertiser IDs that are both in token and marked for sync
            advertiser_token_map = {}
            for token in active_tokens:
                if token.advertiser_ids:
                    for adv_id in token.advertiser_ids:
                        if adv_id in sync_enabled_ids and adv_id not in advertiser_token_map:
                            advertiser_token_map[adv_id] = token.access_token

            # Count skipped advertisers
            all_token_advertisers = set()
            for token in active_tokens:
                if token.advertiser_ids:
                    all_token_advertisers.update(token.advertiser_ids)
            results['advertisers_skipped'] = len(all_token_advertisers - sync_enabled_ids)

            logger.info(
                f"[Task {task_id}] Will sync performance data for {len(advertiser_token_map)} advertisers, "
                f"skipped {results['advertisers_skipped']} (sync_enabled=False)"
            )

            for advertiser_id, access_token in advertiser_token_map.items():
                try:
                    logger.info(
                        f"[Task {task_id}] Starting daily performance sync for advertiser {advertiser_id}"
                    )

                    # Create sync task record
                    sync_task = SyncTask(
                        task_id=f"{task_id}_{advertiser_id}",
                        task_type='daily_performance_sync',
                        advertiser_id=advertiser_id,
                        start_date=yesterday_start.date(),
                        end_date=yesterday_end.date(),
                        status='running',
                        started_at=get_current_utc_time()
                    )
                    session.add(sync_task)
                    session.commit()

                    # Initialize performance service
                    perf_service = PerformanceService(session, access_token)

                    total_synced = 0
                    total_failed = 0

                    # Request 1: First 12 hours (00:00 - 12:00)
                    logger.info(
                        f"[Task {task_id}][{advertiser_id}] Syncing first 12 hours: "
                        f"{yesterday_start.strftime('%H:%M')} - {yesterday_noon.strftime('%H:%M')}"
                    )
                    sync_result_1 = perf_service.sync_hourly_performance(
                        advertiser_id=advertiser_id,
                        start_datetime=yesterday_start.strftime('%Y-%m-%d %H:%M:%S'),
                        end_datetime=yesterday_noon.strftime('%Y-%m-%d %H:%M:%S')
                    )
                    total_synced += sync_result_1.get('synced_count', 0)
                    total_failed += sync_result_1.get('failed_count', 0)

                    # Small delay between requests
                    time.sleep(2)

                    # Request 2: Second 12 hours (12:00 - 24:00)
                    logger.info(
                        f"[Task {task_id}][{advertiser_id}] Syncing second 12 hours: "
                        f"{yesterday_noon.strftime('%H:%M')} - {yesterday_end.strftime('%H:%M')}"
                    )
                    sync_result_2 = perf_service.sync_hourly_performance(
                        advertiser_id=advertiser_id,
                        start_datetime=yesterday_noon.strftime('%Y-%m-%d %H:%M:%S'),
                        end_datetime=yesterday_end.strftime('%Y-%m-%d %H:%M:%S')
                    )
                    total_synced += sync_result_2.get('synced_count', 0)
                    total_failed += sync_result_2.get('failed_count', 0)

                    # Update sync task record
                    sync_task.status = 'completed'
                    sync_task.progress = 100
                    sync_task.completed_at = get_current_utc_time()
                    sync_task.result_summary = {
                        'success': True,
                        'request_1': sync_result_1,
                        'request_2': sync_result_2,
                        'total_synced': total_synced,
                        'total_failed': total_failed
                    }
                    session.commit()

                    results['advertisers_processed'] += 1
                    results['total_records_synced'] += total_synced
                    results['sync_results'].append({
                        'advertiser_id': advertiser_id,
                        'success': True,
                        'synced_count': total_synced,
                        'failed_count': total_failed,
                        'requests': 2
                    })

                    logger.info(
                        f"[Task {task_id}] Advertiser {advertiser_id} daily sync completed: "
                        f"{total_synced} records synced in 2 requests"
                    )

                except Exception as e:
                    error_msg = f"Error syncing daily performance for advertiser {advertiser_id}: {str(e)}"
                    logger.error(f"[Task {task_id}] {error_msg}")
                    results['errors'].append(error_msg)
                    results['advertisers_failed'] += 1

                    # Update sync task record with error
                    try:
                        sync_task = session.query(SyncTask).filter_by(
                            task_id=f"{task_id}_{advertiser_id}"
                        ).first()
                        if sync_task:
                            sync_task.status = 'failed'
                            sync_task.error_message = str(e)
                            sync_task.completed_at = get_current_utc_time()
                            session.commit()
                    except Exception:
                        pass

                    continue

            results['completed_at'] = datetime.now().isoformat()
            results['success'] = True

            logger.info(
                f"[Task {task_id}] Daily performance data sync completed: "
                f"{results['advertisers_processed']} advertisers processed, "
                f"{results['advertisers_failed']} failed, "
                f"{results['total_records_synced']} total records synced"
            )

            return results

        except Exception as e:
            logger.error(f"[Task {task_id}] Daily performance data sync failed: {e}")
            results['success'] = False
            results['error'] = str(e)
            raise