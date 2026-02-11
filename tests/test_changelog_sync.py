"""
Test suite for Changelog Sync Service

Tests for changelog synchronization functionality including:
- Task creation
- Status checking
- CSV parsing
- Database synchronization
"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import unittest
import json
import time
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock

from src.models.database import db
from src.models.models import Changelog, ChangelogTask, AuthToken
from src.services.changelog_service import ChangelogSyncService

SessionLocal = db.get_session


class TestChangelogSync(unittest.TestCase):
    """Test cases for changelog synchronization"""

    @classmethod
    def setUpClass(cls):
        """Set up test database and service"""
        # Use real PostgreSQL database connection
        cls.db = SessionLocal()

        # Test data
        cls.test_advertiser_id = "7344928260997824514"

        # Get existing access token from database
        token_record = cls.db.query(AuthToken).filter(
            AuthToken.advertiser_ids.contains([cls.test_advertiser_id]),
            AuthToken.is_active == True
        ).first()

        if not token_record:
            raise ValueError(f"No active access token found for advertiser {cls.test_advertiser_id}")

        cls.test_access_token = token_record.access_token

        # Initialize service
        cls.service = ChangelogSyncService(cls.db, cls.test_access_token)

    @classmethod
    def tearDownClass(cls):
        """Clean up test database"""
        cls.db.close()

    def setUp(self):
        """Set up before each test"""
        # Clear changelog and task tables
        self.db.query(Changelog).delete()
        self.db.query(ChangelogTask).delete()
        self.db.commit()

    def test_create_sync_task_success(self):
        """Test creating a changelog sync task"""
        # Mock API response
        mock_response = {
            'task_id': 'test_task_123',
            'request_id': 'req_456'
        }

        with patch.object(self.service.client, 'create_changelog_task', return_value=mock_response):
            start_time = datetime(2026, 1, 1, 0, 0, 0)
            end_time = datetime(2026, 1, 10, 1, 0, 0)

            result = self.service.create_sync_task(
                advertiser_id=self.test_advertiser_id,
                start_time=start_time,
                end_time=end_time
            )

            # Verify result
            self.assertTrue(result['success'])
            self.assertEqual(result['task_id'], 'test_task_123')
            self.assertEqual(result['advertiser_id'], self.test_advertiser_id)

            # Verify database record
            task = self.db.query(ChangelogTask).filter_by(task_id='test_task_123').first()
            self.assertIsNotNone(task)
            self.assertEqual(task.advertiser_id, self.test_advertiser_id)
            self.assertEqual(task.status, 'PENDING')

    def test_check_task_status(self):
        """Test checking task status"""
        # Create test task
        task = ChangelogTask(
            advertiser_id=self.test_advertiser_id,
            task_id='test_task_456',
            request_id='req_789',
            start_time=datetime(2024, 1, 1, 0, 0, 0),
            end_time=datetime(2024, 1, 1, 1, 0, 0),
            status='PENDING'
        )
        self.db.add(task)
        self.db.commit()

        # Mock API response
        mock_response = {
            'status': 'SUCCESS',
            'task_id': 'test_task_456'
        }

        with patch.object(self.service.client, 'check_changelog_task', return_value=mock_response):
            result = self.service.check_task_status('test_task_456')

            # Verify result
            self.assertEqual(result['status'], 'SUCCESS')
            self.assertEqual(result['task_id'], 'test_task_456')

            # Verify database update
            task = self.db.query(ChangelogTask).filter_by(task_id='test_task_456').first()
            self.assertEqual(task.status, 'SUCCESS')
            self.assertIsNotNone(task.completed_at)

    def test_parse_csv_single_record(self):
        """Test CSV parsing with single record"""
        csv_content = """\\r\\nTime,log_object_type,Object ID,Object,Operator,Source,App ID,Activity details\\r\\n2024-01-01 10:30,Ad group,123456,Budget & Schedule,user@example.com,Marketing API,789012,"[{\\"action\\": \\"Change\\", \\"name\\": \\"Budget\\", \\"before_after\\": [{\\"before\\": \\"50.00 USD\\", \\"after\\": \\"20.00 USD\\"}]}]"\\r\\n"""

        changelogs = self.service._parse_csv(csv_content, self.test_advertiser_id)

        # Verify parsing
        self.assertEqual(len(changelogs), 1)
        changelog = changelogs[0]

        self.assertEqual(changelog['advertiser_id'], self.test_advertiser_id)
        self.assertEqual(changelog['log_object_type'], 'Ad group')
        self.assertEqual(changelog['object_id'], '123456')
        self.assertEqual(changelog['object_name'], 'Budget & Schedule')
        self.assertEqual(changelog['operator'], 'user@example.com')
        self.assertEqual(changelog['source'], 'Marketing API')
        self.assertEqual(changelog['app_id'], '789012')

        # Verify extracted fields
        self.assertEqual(changelog['action'], 'Change')
        self.assertEqual(changelog['detail_name'], 'Budget')
        self.assertEqual(changelog['before_value'], '50.00 USD')
        self.assertEqual(changelog['after_value'], '20.00 USD')

        # Verify JSON preservation
        self.assertIsNotNone(changelog['activity_details_json'])
        self.assertEqual(len(changelog['activity_details_json']), 1)

    def test_parse_csv_multiple_records(self):
        """Test CSV parsing with multiple records"""
        csv_content = """\\r\\nTime,log_object_type,Object ID,Object,Operator,Source,App ID,Activity details\\r\\n2024-01-01 10:30,Ad group,123456,Budget & Schedule,user@example.com,Marketing API,789012,"[{\\"action\\": \\"Change\\", \\"name\\": \\"Budget\\", \\"before_after\\": [{\\"before\\": \\"50.00\\", \\"after\\": \\"20.00\\"}]}]"\\r\\n2024-01-01 10:35,Campaign,654321,On/Off Status,admin@example.com,TikTok Ads Manager,789012,"[{\\"action\\": \\"Change\\", \\"name\\": \\"Status\\", \\"before_after\\": [{\\"before\\": \\"ENABLE\\", \\"after\\": \\"DISABLE\\"}]}]"\\r\\n"""

        changelogs = self.service._parse_csv(csv_content, self.test_advertiser_id)

        # Verify parsing
        self.assertEqual(len(changelogs), 2)

        # First record
        self.assertEqual(changelogs[0]['log_object_type'], 'Ad group')
        self.assertEqual(changelogs[0]['action'], 'Change')
        self.assertEqual(changelogs[0]['detail_name'], 'Budget')

        # Second record
        self.assertEqual(changelogs[1]['log_object_type'], 'Campaign')
        self.assertEqual(changelogs[1]['action'], 'Change')
        self.assertEqual(changelogs[1]['detail_name'], 'Status')

    def test_parse_csv_invalid_json(self):
        """Test CSV parsing with invalid JSON in activity_details"""
        csv_content = """\\r\\nTime,log_object_type,Object ID,Object,Operator,Source,App ID,Activity details\\r\\n2024-01-01 10:30,Ad group,123456,Budget & Schedule,user@example.com,Marketing API,789012,"invalid json"\\r\\n"""

        changelogs = self.service._parse_csv(csv_content, self.test_advertiser_id)

        # Should still parse, but with None for activity fields
        self.assertEqual(len(changelogs), 1)
        changelog = changelogs[0]

        self.assertEqual(changelog['advertiser_id'], self.test_advertiser_id)
        self.assertIsNone(changelog['action'])
        self.assertIsNone(changelog['detail_name'])
        self.assertIsNone(changelog['before_value'])
        self.assertIsNone(changelog['after_value'])

    def test_sync_single_changelog(self):
        """Test syncing a single changelog record"""
        changelog_data = {
            'advertiser_id': self.test_advertiser_id,
            'log_time': datetime(2024, 1, 1, 10, 30),
            'log_object_type': 'Ad group',
            'object_id': '123456',
            'object_name': 'Budget & Schedule',
            'operator': 'user@example.com',
            'source': 'Marketing API',
            'app_id': '789012',
            'action': 'Change',
            'detail_name': 'Budget',
            'before_value': '50.00 USD',
            'after_value': '20.00 USD',
            'activity_details_json': [{"action": "Change", "name": "Budget"}],
            'raw_data': {}
        }

        result = self.service._sync_single_changelog(changelog_data)
        self.db.commit()

        # Verify result
        self.assertTrue(result)

        # Verify database record
        changelog = self.db.query(Changelog).filter_by(
            advertiser_id=self.test_advertiser_id,
            object_id='123456'
        ).first()

        self.assertIsNotNone(changelog)
        self.assertEqual(changelog.log_object_type, 'Ad group')
        self.assertEqual(changelog.action, 'Change')
        self.assertEqual(changelog.detail_name, 'Budget')
        self.assertEqual(changelog.before_value, '50.00 USD')
        self.assertEqual(changelog.after_value, '20.00 USD')

    def test_sync_single_changelog_upsert(self):
        """Test upserting a changelog record (update on conflict)"""
        # First insert
        changelog_data = {
            'advertiser_id': self.test_advertiser_id,
            'log_time': datetime(2024, 1, 1, 10, 30),
            'log_object_type': 'Ad group',
            'object_id': '123456',
            'object_name': 'Budget & Schedule',
            'operator': 'user@example.com',
            'source': 'Marketing API',
            'app_id': '789012',
            'action': 'Change',
            'detail_name': 'Budget',
            'before_value': '50.00 USD',
            'after_value': '20.00 USD',
            'activity_details_json': [],
            'raw_data': {}
        }

        self.service._sync_single_changelog(changelog_data)
        self.db.commit()

        # Second insert with same unique keys but different values
        changelog_data['before_value'] = '100.00 USD'
        changelog_data['after_value'] = '30.00 USD'

        self.service._sync_single_changelog(changelog_data)
        self.db.commit()

        # Verify only one record exists with updated values
        changelogs = self.db.query(Changelog).filter_by(
            advertiser_id=self.test_advertiser_id,
            object_id='123456'
        ).all()

        self.assertEqual(len(changelogs), 1)
        self.assertEqual(changelogs[0].before_value, '100.00 USD')
        self.assertEqual(changelogs[0].after_value, '30.00 USD')

    def test_download_and_sync_success(self):
        """Test complete download and sync workflow"""
        # Create test task
        task = ChangelogTask(
            advertiser_id=self.test_advertiser_id,
            task_id='test_task_789',
            request_id='req_101',
            start_time=datetime(2024, 1, 1, 0, 0, 0),
            end_time=datetime(2024, 1, 1, 1, 0, 0),
            status='SUCCESS'
        )
        self.db.add(task)
        self.db.commit()

        # Mock CSV data
        csv_content = """\\r\\nTime,log_object_type,Object ID,Object,Operator,Source,App ID,Activity details\\r\\n2024-01-01 10:30,Ad group,123456,Budget & Schedule,user@example.com,Marketing API,789012,"[{\\"action\\": \\"Change\\", \\"name\\": \\"Budget\\", \\"before_after\\": [{\\"before\\": \\"50.00\\", \\"after\\": \\"20.00\\"}]}]"\\r\\n"""

        # Mock API response
        mock_response = {
            'changelog_parsed': {
                'file_data': csv_content.encode('utf-8'),
                'file_name': 'changelog_test.csv'
            }
        }

        with patch.object(self.service.client, 'download_changelog', return_value=mock_response):
            result = self.service.download_and_sync('test_task_789')

            # Verify result
            self.assertTrue(result['success'])
            self.assertEqual(result['synced_count'], 1)
            self.assertEqual(result['failed_count'], 0)

            # Verify task update
            task = self.db.query(ChangelogTask).filter_by(task_id='test_task_789').first()
            self.assertEqual(task.status, 'SYNCED')
            self.assertEqual(task.total_records, 1)
            self.assertEqual(task.synced_records, 1)
            self.assertEqual(task.file_name, 'changelog_test.csv')
            self.assertIsNotNone(task.csv_content)
            self.assertEqual(task.csv_content, csv_content)

            # Verify changelog record
            changelog = self.db.query(Changelog).first()
            self.assertIsNotNone(changelog)
            print(changelog.__dict__)
            self.assertEqual(changelog.action, 'Change')

    def test_download_and_sync_task_not_found(self):
        """Test download and sync with non-existent task"""
        with self.assertRaises(ValueError) as context:
            self.service.download_and_sync('non_existent_task')

        self.assertIn('not found', str(context.exception))

    def test_download_and_sync_task_not_success(self):
        """Test download and sync with task not in SUCCESS status"""
        # Create test task with PENDING status
        task = ChangelogTask(
            advertiser_id=self.test_advertiser_id,
            task_id='test_task_pending',
            request_id='req_202',
            start_time=datetime(2024, 1, 1, 0, 0, 0),
            end_time=datetime(2024, 1, 1, 1, 0, 0),
            status='PENDING'
        )
        self.db.add(task)
        self.db.commit()

        with self.assertRaises(ValueError) as context:
            self.service.download_and_sync('test_task_pending')

        self.assertIn('not in SUCCESS status', str(context.exception))

    def test_sync_last_hour_workflow(self):
        """Test sync_last_hour complete workflow"""
        # Mock create_sync_task
        mock_create_response = {
            'task_id': 'test_hourly_task',
            'request_id': 'req_303',
            'success': True
        }

        # Mock check_task_status to return SUCCESS immediately
        mock_status_response = {
            'task_id': 'test_hourly_task',
            'status': 'SUCCESS'
        }

        # Mock download response
        csv_content = """\\r\\nTime,log_object_type,Object ID,Object,Operator,Source,App ID,Activity details\\r\\n2024-01-01 10:30,Campaign,789,On/Off Status,admin@test.com,Marketing API,111,"[{\\"action\\": \\"Change\\", \\"name\\": \\"Status\\", \\"before_after\\": [{\\"before\\": \\"ENABLE\\", \\"after\\": \\"DISABLE\\"}]}]"\\r\\n"""

        mock_download_response = {
            'changelog_parsed': {
                'file_data': csv_content.encode('utf-8'),
                'file_name': 'hourly_changelog.csv'
            }
        }

        with patch.object(self.service.client, 'create_changelog_task', return_value={'task_id': 'test_hourly_task', 'request_id': 'req_303'}), \
             patch.object(self.service.client, 'check_changelog_task', return_value=mock_status_response), \
             patch.object(self.service.client, 'download_changelog', return_value=mock_download_response):

            result = self.service.sync_last_hour(self.test_advertiser_id)

            # Verify result
            self.assertTrue(result['success'])
            self.assertEqual(result['synced_count'], 1)

            # Verify changelog was created
            changelog = self.db.query(Changelog).first()
            self.assertIsNotNone(changelog)
            self.assertEqual(changelog.log_object_type, 'Campaign')

    def test_parse_csv_empty_content(self):
        """Test CSV parsing with empty content"""
        csv_content = ""

        changelogs = self.service._parse_csv(csv_content, self.test_advertiser_id)

        # Should return empty list
        self.assertEqual(len(changelogs), 0)

    def test_parse_csv_no_header(self):
        """Test CSV parsing with no header"""
        csv_content = """\\r\\nSome random text without header\\r\\n"""

        changelogs = self.service._parse_csv(csv_content, self.test_advertiser_id)

        # Should return empty list
        self.assertEqual(len(changelogs), 0)

    def test_sync_changelog_real_data_date_range(self):
        """
        Test changelog sync with real data for 2026-01-01 to 2026-01-10

        This test uses real API calls without mocking to:
        1. Create a changelog sync task
        2. Wait for task completion
        3. Download and sync changelog to database
        """
        # Define date range
        start_time = datetime(2026, 1, 1, 0, 0, 0)
        end_time = datetime(2026, 1, 30, 23, 59, 59)

        print(f"\n=== Testing Real Changelog Sync ===")
        print(f"Advertiser ID: {self.test_advertiser_id}")
        print(f"Date Range: {start_time} to {end_time}")

        # Step 1: Create sync task with real API call
        print("\n[Step 1] Creating changelog sync task...")
        task_result = self.service.create_sync_task(
            advertiser_id=self.test_advertiser_id,
            start_time=start_time,
            end_time=end_time
        )

        self.assertTrue(task_result['success'])
        task_id = task_result['task_id']
        print(f"Task created successfully: task_id={task_id}")
        print(f"Request ID: {task_result.get('request_id')}")

        # Verify task saved to database
        task = self.db.query(ChangelogTask).filter_by(task_id=task_id).first()
        self.assertIsNotNone(task)
        self.assertEqual(task.status, 'PENDING')
        self.assertEqual(task.advertiser_id, self.test_advertiser_id)
        print(f"Task saved to database with status: {task.status}")

        # Step 2: Wait for task completion
        print("\n[Step 2] Waiting for task to complete...")
        max_wait_time = 300  # 5 minutes
        wait_interval = 10   # 10 seconds
        elapsed_time = 0

        while elapsed_time < max_wait_time:
            status_result = self.service.check_task_status(task_id)
            status = status_result['status']
            print(f"  Task status: {status} (elapsed: {elapsed_time}s)")

            if status == 'SUCCESS':
                print(f"Task completed successfully!")
                break
            elif status == 'FAILED':
                self.fail(f"Task {task_id} failed: {status_result.get('error_message')}")
            else:
                time.sleep(wait_interval)
                elapsed_time += wait_interval

        if elapsed_time >= max_wait_time:
            self.fail(f"Task {task_id} timeout after {max_wait_time}s")

        # Verify task status updated in database
        self.db.refresh(task)
        self.assertEqual(task.status, 'SUCCESS')
        self.assertIsNotNone(task.completed_at)
        print(f"Task completed_at: {task.completed_at}")

        # Step 3: Download and sync changelog to database
        print("\n[Step 3] Downloading and syncing changelog data...")
        sync_result = self.service.download_and_sync(task_id)

        self.assertTrue(sync_result['success'])
        print(f"Sync completed:")
        print(f"  Total records: {sync_result['total_records']}")
        print(f"  Synced count: {sync_result['synced_count']}")
        print(f"  Failed count: {sync_result['failed_count']}")

        # Verify task updated with sync statistics
        self.db.refresh(task)
        self.assertEqual(task.status, 'SYNCED')
        self.assertEqual(task.total_records, sync_result['total_records'])
        self.assertEqual(task.synced_records, sync_result['synced_count'])
        self.assertIsNotNone(task.file_name)
        self.assertIsNotNone(task.csv_content)
        print(f"File name: {task.file_name}")

        # Verify changelog records in database
        changelogs = self.db.query(Changelog).filter_by(
            advertiser_id=self.test_advertiser_id
        ).all()

        print(f"\n[Results] Changelog records in database: {len(changelogs)}")
        self.assertEqual(len(changelogs), sync_result['synced_count'])

        # Print sample of synced records
        if changelogs:
            print("\nSample changelog records:")
            for i, log in enumerate(changelogs[:5]):
                print(f"  [{i+1}] {log.log_time} | {log.log_object_type} | "
                      f"{log.object_name} | {log.action} | {log.detail_name}")

        print("\n=== Test Completed Successfully ===")

    def test_changelog_query_filtering(self):
        """Test querying changelogs with various filters"""
        # Create multiple changelog records
        changelogs_data = [
            {
                'advertiser_id': self.test_advertiser_id,
                'log_time': datetime(2024, 1, 1, 10, 30),
                'log_object_type': 'Campaign',
                'object_id': '111',
                'object_name': 'Budget & Schedule',
                'operator': 'user1@example.com',
                'source': 'Marketing API',
                'app_id': '789012',
                'action': 'Change',
                'detail_name': 'Budget',
                'before_value': '100.00',
                'after_value': '200.00'
            },
            {
                'advertiser_id': self.test_advertiser_id,
                'log_time': datetime(2024, 1, 1, 11, 30),
                'log_object_type': 'Ad group',
                'object_id': '222',
                'object_name': 'On/Off Status',
                'operator': 'user2@example.com',
                'source': 'TikTok Ads Manager',
                'app_id': '789012',
                'action': 'Change',
                'detail_name': 'Status',
                'before_value': 'ENABLE',
                'after_value': 'DISABLE'
            }
        ]

        for data in changelogs_data:
            changelog = Changelog(**data)
            self.db.add(changelog)
        self.db.commit()

        # Test filter by log_object_type
        campaigns = self.db.query(Changelog).filter_by(log_object_type='Campaign').all()
        self.assertEqual(len(campaigns), 1)
        self.assertEqual(campaigns[0].object_id, '111')

        # Test filter by operator
        user1_logs = self.db.query(Changelog).filter_by(operator='user1@example.com').all()
        self.assertEqual(len(user1_logs), 1)

        # Test filter by detail_name
        budget_changes = self.db.query(Changelog).filter_by(detail_name='Budget').all()
        self.assertEqual(len(budget_changes), 1)
        self.assertEqual(budget_changes[0].before_value, '100.00')


class TestChangelogTaskTracking(unittest.TestCase):
    """Test cases for changelog task tracking"""

    @classmethod
    def setUpClass(cls):
        """Set up test database"""
        cls.db = SessionLocal()

    @classmethod
    def tearDownClass(cls):
        """Clean up test database"""
        cls.db.close()

    def setUp(self):
        """Set up before each test"""
        self.db.query(ChangelogTask).delete()
        self.db.commit()

    def test_create_changelog_task(self):
        """Test creating a changelog task record"""
        task = ChangelogTask(
            advertiser_id='7344928260997824514',
            task_id='task_123',
            request_id='req_456',
            start_time=datetime(2024, 1, 1, 0, 0, 0),
            end_time=datetime(2024, 1, 1, 1, 0, 0),
            status='PENDING'
        )
        self.db.add(task)
        self.db.commit()

        # Verify
        saved_task = self.db.query(ChangelogTask).filter_by(task_id='task_123').first()
        self.assertIsNotNone(saved_task)
        self.assertEqual(saved_task.status, 'PENDING')
        self.assertEqual(saved_task.total_records, 0)

    def test_update_task_status(self):
        """Test updating task status"""
        task = ChangelogTask(
            advertiser_id='7344928260997824514',
            task_id='task_456',
            start_time=datetime(2024, 1, 1, 0, 0, 0),
            end_time=datetime(2024, 1, 1, 1, 0, 0),
            status='PENDING'
        )
        self.db.add(task)
        self.db.commit()

        # Update status
        task.status = 'SUCCESS'
        task.completed_at = datetime.utcnow()
        self.db.commit()

        # Verify
        updated_task = self.db.query(ChangelogTask).filter_by(task_id='task_456').first()
        self.assertEqual(updated_task.status, 'SUCCESS')
        self.assertIsNotNone(updated_task.completed_at)

    def test_update_task_statistics(self):
        """Test updating task statistics"""
        task = ChangelogTask(
            advertiser_id='7344928260997824514',
            task_id='task_789',
            start_time=datetime(2024, 1, 1, 0, 0, 0),
            end_time=datetime(2024, 1, 1, 1, 0, 0),
            status='SUCCESS'
        )
        self.db.add(task)
        self.db.commit()

        # Update statistics
        task.total_records = 100
        task.synced_records = 95
        task.failed_records = 5
        task.status = 'SYNCED'
        self.db.commit()

        # Verify
        updated_task = self.db.query(ChangelogTask).filter_by(task_id='task_789').first()
        self.assertEqual(updated_task.total_records, 100)
        self.assertEqual(updated_task.synced_records, 95)
        self.assertEqual(updated_task.failed_records, 5)


if __name__ == '__main__':
    unittest.main()
