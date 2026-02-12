"""
Changelog Sync Service

处理 TikTok Ads 操作日志的同步功能
"""

import csv
import io
import json
import time
from datetime import datetime, timedelta
from typing import Dict, Any, List
from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert

from ..services.tiktok_client import TikTokAPIClient
from ..models.models import Changelog, ChangelogTask
from ..utils.logger import logger
from ..utils.helpers import get_current_utc_time, parse_timestamp


class ChangelogSyncService:
    """Changelog synchronization service"""

    def __init__(self, db: Session, access_token: str):
        """
        Initialize changelog sync service

        Args:
            db: Database session
            access_token: TikTok API access token
        """
        self.db = db
        self.client = TikTokAPIClient(access_token=access_token)

    def _update_task_error(
        self,
        task_id: str,
        error_type: str,
        error_message: str,
        additional_info: Dict[str, Any] = None
    ) -> None:
        """
        Update task with error information, writing to csv_content field

        Args:
            task_id: Task ID
            error_type: Type of error (e.g., 'API_ERROR', 'TIMEOUT', 'DOWNLOAD_ERROR')
            error_message: Error message
            additional_info: Additional context information
        """
        try:
            task = self.db.query(ChangelogTask).filter(
                ChangelogTask.task_id == task_id
            ).first()

            if task:
                # Build error info as structured text
                error_info = {
                    'error_type': error_type,
                    'error_message': error_message,
                    'timestamp': datetime.now().isoformat(),
                    'advertiser_id': task.advertiser_id,
                    'task_id': task_id,
                    'start_time': task.start_time.isoformat() if task.start_time else None,
                    'end_time': task.end_time.isoformat() if task.end_time else None
                }

                if additional_info:
                    error_info.update(additional_info)

                # Write error info to csv_content as JSON string
                task.csv_content = json.dumps(error_info, ensure_ascii=False, indent=2)
                task.error_message = error_message
                task.status = 'FAILED'
                task.completed_at = get_current_utc_time()
                self.db.commit()

                logger.info(f"Updated task {task_id} with error info in csv_content")

        except Exception as e:
            logger.error(f"Failed to update task error info: {e}")

    def create_sync_task(
        self,
        advertiser_id: str,
        start_time: datetime,
        end_time: datetime
    ) -> Dict[str, Any]:
        """
        Create changelog sync task

        Args:
            advertiser_id: Advertiser ID
            start_time: Start datetime
            end_time: End datetime

        Returns:
            Task information
        """
        task = None
        try:
            # Format datetime for API
            start_time_str = start_time.strftime('%Y-%m-%d %H:%M:%S')
            end_time_str = end_time.strftime('%Y-%m-%d %H:%M:%S')

            # Create task via API
            api_response = self.client.create_changelog_task(
                advertiser_id=advertiser_id,
                start_time=start_time_str,
                end_time=end_time_str
            )

            task_id = api_response.get('task_id')
            request_id = api_response.get('request_id')

            if not task_id:
                raise ValueError("No task_id returned from API")

            # Save task to database
            task = ChangelogTask(
                advertiser_id=advertiser_id,
                task_id=task_id,
                request_id=request_id,
                start_time=start_time,
                end_time=end_time,
                status='PENDING'
            )

            self.db.add(task)
            self.db.commit()
            self.db.refresh(task)

            logger.info(
                f"Created changelog task {task_id} for advertiser {advertiser_id} "
                f"({start_time_str} to {end_time_str})"
            )

            return {
                'success': True,
                'task_id': task_id,
                'request_id': request_id,
                'advertiser_id': advertiser_id,
                'start_time': start_time_str,
                'end_time': end_time_str
            }

        except Exception as e:
            logger.error(f"Failed to create changelog task: {e}")
            self.db.rollback()

            # Create a failed task record to log the error
            error_info = {
                'error_type': 'CREATE_TASK_FAILED',
                'error_message': str(e),
                'timestamp': datetime.now().isoformat(),
                'advertiser_id': advertiser_id,
                'start_time': start_time.isoformat() if start_time else None,
                'end_time': end_time.isoformat() if end_time else None,
                'exception_type': type(e).__name__
            }

            try:
                # Create a failed task record with error info in csv_content
                failed_task = ChangelogTask(
                    advertiser_id=advertiser_id,
                    task_id=f"FAILED_{advertiser_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                    start_time=start_time,
                    end_time=end_time,
                    status='FAILED',
                    error_message=str(e),
                    csv_content=json.dumps(error_info, ensure_ascii=False, indent=2),
                    completed_at=get_current_utc_time()
                )
                self.db.add(failed_task)
                self.db.commit()
                logger.info(f"Created failed task record for advertiser {advertiser_id}")
            except Exception as db_error:
                logger.error(f"Failed to create failed task record: {db_error}")
                self.db.rollback()

            raise

    def check_task_status(self, task_id: str) -> Dict[str, Any]:
        """
        Check changelog task status

        Args:
            task_id: Task ID

        Returns:
            Task status information
        """
        try:
            # Get task from database
            task = self.db.query(ChangelogTask).filter(
                ChangelogTask.task_id == task_id
            ).first()

            if not task:
                raise ValueError(f"Task {task_id} not found")

            # Check status via API
            api_response = self.client.check_changelog_task(
                advertiser_id=task.advertiser_id,
                task_id=task_id
            )

            status = api_response.get('status', 'UNKNOWN')
            error_message = api_response.get('error_message')

            # Update task status in database
            task.status = status
            task.updated_at = get_current_utc_time()

            if status in ['SUCCESS', 'FAILED']:
                task.completed_at = get_current_utc_time()

            if status == 'FAILED':
                task.error_message = error_message
                # Write error info to csv_content
                self._update_task_error(
                    task_id=task_id,
                    error_type='API_TASK_FAILED',
                    error_message=error_message or 'Task failed without error message',
                    additional_info={'api_response': api_response}
                )
            else:
                self.db.commit()

            return {
                'task_id': task_id,
                'status': status,
                'error_message': error_message,
                'advertiser_id': task.advertiser_id,
                'start_time': task.start_time.isoformat(),
                'end_time': task.end_time.isoformat(),
                'created_at': task.created_at.isoformat(),
                'updated_at': task.updated_at.isoformat() if task.updated_at else None
            }

        except Exception as e:
            logger.error(f"Failed to check task status: {e}")
            raise

    def download_and_sync(self, task_id: str) -> Dict[str, Any]:
        """
        Download changelog and sync to database

        Args:
            task_id: Task ID

        Returns:
            Sync result summary
        """
        task = None
        try:
            # Get task from database
            task = self.db.query(ChangelogTask).filter(
                ChangelogTask.task_id == task_id
            ).first()

            if not task:
                raise ValueError(f"Task {task_id} not found")

            if task.status != 'SUCCESS':
                raise ValueError(f"Task {task_id} is not in SUCCESS status (current: {task.status})")

            # Download changelog data
            logger.info(f"Downloading changelog for task {task_id}")
            api_response = self.client.download_changelog(
                advertiser_id=task.advertiser_id,
                task_id=task_id
            )

            # Parse changelog data
            changelog_data = api_response.get('changelog_parsed')
            if not changelog_data:
                error_msg = "No changelog data returned from API"
                self._update_task_error(
                    task_id=task_id,
                    error_type='DOWNLOAD_ERROR',
                    error_message=error_msg,
                    additional_info={'api_response': str(api_response)[:1000]}
                )
                raise ValueError(error_msg)

            file_data = changelog_data.get('file_data')
            file_name = changelog_data.get('file_name')

            if not file_data:
                error_msg = "No file_data in changelog response"
                self._update_task_error(
                    task_id=task_id,
                    error_type='DOWNLOAD_ERROR',
                    error_message=error_msg,
                    additional_info={'changelog_data_keys': list(changelog_data.keys())}
                )
                raise ValueError(error_msg)

            # Update task with file name and csv content
            task.file_name = file_name

            # Handle different file_data formats
            if isinstance(file_data, bytes):
                csv_content = file_data.decode('utf-8')
            elif isinstance(file_data, str):
                # Check if it's a string representation of bytes (e.g., "b'...'")
                if file_data.startswith("b'") or file_data.startswith('b"'):
                    # Remove the b'' wrapper and decode escape sequences
                    import ast
                    try:
                        file_data_bytes = ast.literal_eval(file_data)
                        csv_content = file_data_bytes.decode('utf-8') if isinstance(file_data_bytes, bytes) else file_data_bytes
                    except:
                        # If parsing fails, try stripping the b'' manually
                        csv_content = file_data[2:-1]  # Remove b'...'
                else:
                    csv_content = file_data
            else:
                csv_content = str(file_data)

            task.csv_content = csv_content

            # Parse CSV data
            changelogs = self._parse_csv(csv_content, task.advertiser_id)

            logger.info(f"Parsed {len(changelogs)} changelog records from CSV")

            # Sync to database
            synced_count = 0
            failed_count = 0
            sync_errors = []

            for changelog_data in changelogs:
                try:
                    self._sync_single_changelog(changelog_data)
                    synced_count += 1
                except Exception as e:
                    failed_count += 1
                    sync_errors.append(str(e))
                    logger.error(f"Failed to sync changelog: {e}")

            # Commit all changes
            self.db.commit()

            # Update task statistics
            task.total_records = len(changelogs)
            task.synced_records = synced_count
            task.failed_records = failed_count
            task.status = 'SYNCED'
            task.completed_at = get_current_utc_time()

            # If there were sync errors, append them to csv_content
            if sync_errors:
                error_summary = f"\n\n--- SYNC ERRORS ({len(sync_errors)}) ---\n"
                error_summary += "\n".join(sync_errors[:50])  # Limit to first 50 errors
                if len(sync_errors) > 50:
                    error_summary += f"\n... and {len(sync_errors) - 50} more errors"
                task.csv_content = (task.csv_content or '') + error_summary

            self.db.commit()

            logger.info(
                f"Changelog sync completed for task {task_id}: "
                f"{synced_count} synced, {failed_count} failed"
            )

            return {
                'success': True,
                'task_id': task_id,
                'total_records': len(changelogs),
                'synced_count': synced_count,
                'failed_count': failed_count
            }

        except Exception as e:
            logger.error(f"Failed to download and sync changelog: {e}")
            self.db.rollback()

            # Update task with error info in csv_content
            if task:
                self._update_task_error(
                    task_id=task_id,
                    error_type='SYNC_ERROR',
                    error_message=str(e),
                    additional_info={'exception_type': type(e).__name__}
                )

            raise

    def _parse_csv(self, csv_content: str, advertiser_id: str) -> List[Dict[str, Any]]:
        """
        Parse CSV content to changelog records

        Args:
            csv_content: CSV string content
            advertiser_id: Advertiser ID

        Returns:
            List of changelog dictionaries
        """
        changelogs = []

        # Handle the case where csv_content starts with "b'" (bytes string representation)
        if csv_content.startswith("b'") or csv_content.startswith('b"'):
            # Remove the b'...' wrapper
            csv_content = csv_content[2:-1]
            # Decode escape sequences
            csv_content = csv_content.encode().decode('unicode_escape')

        # Split CSV content by lines - try different line endings
        if '\r\n' in csv_content:
            lines = csv_content.strip().split('\r\n')
        elif '\n' in csv_content:
            lines = csv_content.strip().split('\n')
        else:
            lines = [csv_content.strip()]

        # Find the header line (starts with "Time,")
        header_index = -1
        for i, line in enumerate(lines):
            if line.startswith('Time,'):
                header_index = i
                break

        if header_index == -1:
            logger.error("CSV header not found")
            return changelogs

        # Parse CSV from header
        csv_lines = lines[header_index:]
        csv_string = '\n'.join(csv_lines)

        reader = csv.DictReader(io.StringIO(csv_string))

        for row in reader:
            try:
                # Parse time
                log_time_str = row.get('Time', '').strip()
                if not log_time_str:
                    continue

                log_time = datetime.strptime(log_time_str, '%Y-%m-%d %H:%M')

                # Parse activity details JSON
                activity_details_str = row.get('Activity details', '')
                activity_details = None
                action = None
                detail_name = None
                before_value = None
                after_value = None

                try:
                    activity_details = json.loads(activity_details_str)

                    # Extract first activity details for separate fields
                    if activity_details and len(activity_details) > 0:
                        first_activity = activity_details[0]
                        action = first_activity.get('action', '')
                        detail_name = first_activity.get('name', '')

                        # Extract before/after values
                        before_after = first_activity.get('before_after', [])
                        if before_after and len(before_after) > 0:
                            before_value = before_after[0].get('before', '')
                            after_value = before_after[0].get('after', '')
                except:
                    pass

                changelog = {
                    'advertiser_id': advertiser_id,
                    'log_time': log_time,
                    'log_object_type': row.get('log_object_type', '').strip(),
                    'object_id': row.get('Object ID', '').strip(),
                    'object_name': row.get('Object', '').strip(),
                    'operator': row.get('Operator', '').strip(),
                    'source': row.get('Source', '').strip(),
                    'app_id': row.get('App ID', '').strip(),
                    'action': action,
                    'detail_name': detail_name,
                    'before_value': before_value,
                    'after_value': after_value,
                    'activity_details_json': activity_details,
                    'raw_data': dict(row)
                }

                changelogs.append(changelog)

            except Exception as e:
                logger.error(f"Failed to parse CSV row: {e}")
                continue

        return changelogs

    def _sync_single_changelog(self, changelog_data: Dict[str, Any]) -> bool:
        """
        Sync single changelog record to database

        Args:
            changelog_data: Changelog data dictionary

        Returns:
            True if successful
        """
        # Upsert changelog
        stmt = insert(Changelog).values(**changelog_data)
        stmt = stmt.on_conflict_do_update(
            index_elements=[
                'advertiser_id', 'log_time', 'log_object_type', 'object_id',
                'object_name', 'operator', 'action', 'detail_name'
            ],
            set_={
                'before_value': stmt.excluded.before_value,
                'after_value': stmt.excluded.after_value,
                'activity_details_json': stmt.excluded.activity_details_json,
                'source': stmt.excluded.source,
                'app_id': stmt.excluded.app_id,
                'raw_data': stmt.excluded.raw_data
            }
        )

        self.db.execute(stmt)
        return True

    def sync_changelog(
        self,
        advertiser_id: str,
        start_time: datetime = None,
        end_time: datetime = None
    ) -> Dict[str, Any]:
        """
        Sync changelog for a specified time range

        This is a general-purpose method for syncing changelog data.
        It creates a task, polls for completion, and syncs the results.

        Args:
            advertiser_id: Advertiser ID
            start_time: Start time (default: yesterday 00:00:00)
            end_time: End time (default: today 00:00:00)

        Returns:
            Sync result dict with keys:
            - success: bool
            - task_id: str
            - status: str (SUCCESS, FAILED, TIMEOUT)
            - synced_count: int (if successful)
            - failed_count: int (if successful)
            - error: str (if failed)
        """
        # Set default time range: yesterday 00:00:00 to today 00:00:00
        if start_time is None or end_time is None:
            today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            if end_time is None:
                end_time = today
            if start_time is None:
                start_time = today - timedelta(days=1)

        logger.info(
            f"Starting changelog sync for advertiser {advertiser_id} "
            f"from {start_time} to {end_time}"
        )

        task_id = None
        try:
            # Create task
            task_result = self.create_sync_task(advertiser_id, start_time, end_time)
            task_id = task_result['task_id']
        except Exception as e:
            logger.error(f"Failed to create changelog task: {e}")
            return {
                'success': False,
                'task_id': None,
                'status': 'CREATE_FAILED',
                'error': str(e),
                'advertiser_id': advertiser_id,
                'start_time': start_time.isoformat(),
                'end_time': end_time.isoformat()
            }

        # Wait for task to complete (with timeout)
        max_wait_time = 300  # 5 minutes
        wait_interval = 10   # 10 seconds
        elapsed_time = 0
        final_status = None
        last_error_message = None

        while elapsed_time < max_wait_time:
            try:
                status_result = self.check_task_status(task_id)
                status = status_result['status']
                last_error_message = status_result.get('error_message')

                if status == 'SUCCESS':
                    logger.info(f"Task {task_id} completed successfully")
                    final_status = 'SUCCESS'
                    break
                elif status == 'FAILED':
                    logger.error(f"Task {task_id} failed: {last_error_message}")
                    final_status = 'FAILED'
                    break
                else:
                    logger.info(f"Task {task_id} status: {status}, waiting...")
                    time.sleep(wait_interval)
                    elapsed_time += wait_interval
            except Exception as e:
                logger.error(f"Error checking task status: {e}")
                last_error_message = str(e)
                time.sleep(wait_interval)
                elapsed_time += wait_interval

        # Handle timeout
        if elapsed_time >= max_wait_time and final_status is None:
            logger.error(f"Task {task_id} timeout after {max_wait_time}s")
            # Write timeout error to csv_content
            self._update_task_error(
                task_id=task_id,
                error_type='TIMEOUT',
                error_message=f'Task timeout after {max_wait_time}s',
                additional_info={
                    'max_wait_time': max_wait_time,
                    'elapsed_time': elapsed_time
                }
            )
            return {
                'success': False,
                'task_id': task_id,
                'status': 'TIMEOUT',
                'error': f'Task timeout after {max_wait_time}s',
                'advertiser_id': advertiser_id,
                'start_time': start_time.isoformat(),
                'end_time': end_time.isoformat()
            }

        # Handle failed task - error already written to csv_content by check_task_status
        if final_status == 'FAILED':
            return {
                'success': False,
                'task_id': task_id,
                'status': 'FAILED',
                'error': last_error_message or 'Task failed',
                'advertiser_id': advertiser_id,
                'start_time': start_time.isoformat(),
                'end_time': end_time.isoformat()
            }

        # Download and sync only on SUCCESS
        try:
            sync_result = self.download_and_sync(task_id)
            return {
                'success': sync_result.get('success', False),
                'task_id': task_id,
                'status': 'SUCCESS',
                'total_records': sync_result.get('total_records', 0),
                'synced_count': sync_result.get('synced_count', 0),
                'failed_count': sync_result.get('failed_count', 0),
                'advertiser_id': advertiser_id,
                'start_time': start_time.isoformat(),
                'end_time': end_time.isoformat()
            }
        except Exception as e:
            # Error already written to csv_content by download_and_sync
            return {
                'success': False,
                'task_id': task_id,
                'status': 'SYNC_ERROR',
                'error': str(e),
                'advertiser_id': advertiser_id,
                'start_time': start_time.isoformat(),
                'end_time': end_time.isoformat()
            }

    # Keep sync_last_hour as an alias for backward compatibility
    def sync_last_hour(self, advertiser_id: str) -> Dict[str, Any]:
        """
        Sync changelog for the last hour (backward compatibility wrapper)

        Args:
            advertiser_id: Advertiser ID

        Returns:
            Sync result
        """
        now = datetime.now()
        end_time = now.replace(minute=0, second=0, microsecond=0)
        start_time = end_time - timedelta(hours=1)

        return self.sync_changelog(advertiser_id, start_time, end_time)
