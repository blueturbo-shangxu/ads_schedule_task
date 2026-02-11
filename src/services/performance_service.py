"""Performance data service for fetching and storing hourly metrics"""
import time
from typing import Dict, Any, List, Optional, Callable
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert
from ..models.models import HourlyPerformance
from ..services.tiktok_client import TikTokAPIClient
from ..utils.logger import logger
from ..utils.helpers import get_current_utc_time
from ..utils.redis_client import redis_client, sync_progress_manager


class PerformanceService:
    """Service for fetching and storing performance data"""

    def __init__(self, db_session: Session, access_token: str):
        """
        Initialize performance service

        Args:
            db_session: Database session
            access_token: TikTok API access token
        """
        self.db = db_session
        self.client = TikTokAPIClient(access_token)
        self.redis = redis_client
        self.progress_manager = sync_progress_manager

    def _fetch_with_retry(
        self,
        fetch_func: Callable,
        max_retries: int = 3,
        initial_delay: float = 1.0
    ) -> Any:
        """
        Fetch data with retry and exponential backoff

        Args:
            fetch_func: Function to fetch data
            max_retries: Maximum retry attempts
            initial_delay: Initial delay in seconds

        Returns:
            Fetched data

        Raises:
            Exception: If all retries fail
        """
        for attempt in range(max_retries):
            try:
                return fetch_func()
            except Exception as e:
                if attempt == max_retries - 1:
                    logger.error(f"Fetch failed after {max_retries} attempts: {e}")
                    raise

                delay = initial_delay * (2 ** attempt)
                logger.warning(
                    f"Fetch attempt {attempt + 1} failed: {e}. "
                    f"Retrying in {delay}s..."
                )
                time.sleep(delay)

    def _execute_with_retry(
        self,
        execute_func: Callable,
        max_retries: int = 3
    ) -> bool:
        """
        Execute database operation with retry

        Args:
            execute_func: Function to execute
            max_retries: Maximum retry attempts

        Returns:
            True if successful

        Raises:
            Exception: If all retries fail
        """
        for attempt in range(max_retries):
            savepoint = None
            try:
                savepoint = self.db.begin_nested()
                result = execute_func()
                savepoint.commit()
                return result
            except Exception as e:
                if savepoint:
                    savepoint.rollback()

                if attempt == max_retries - 1:
                    raise

                delay = 2 ** attempt
                logger.warning(f"DB operation failed (attempt {attempt + 1}): {e}. Retrying in {delay}s...")
                time.sleep(delay)

    def _sync_single_performance(self, record: Dict[str, Any], advertiser_id: str) -> bool:
        """
        Sync single performance record with retry

        Args:
            record: Performance record from API
            advertiser_id: Advertiser ID

        Returns:
            True if successful

        Raises:
            Exception: If all retries fail
        """
        def _do_sync():
            # Extract dimensions
            dimensions = record.get('dimensions', {})
            ad_id = dimensions.get('ad_id')
            stat_time_hour = dimensions.get('stat_time_hour')

            if not ad_id or not stat_time_hour:
                logger.warning(f"Missing required dimensions in record: {record}")
                return False

            # Convert stat_time_hour to datetime
            stat_dt = datetime.strptime(stat_time_hour, '%Y-%m-%d %H:%M:%S')

            # Extract metrics
            metrics = record.get('metrics', {})

            # Prepare performance record
            perf_record = {
                'advertiser_id': advertiser_id,
                'campaign_id': dimensions.get('campaign_id'),
                'campaign_name': dimensions.get('campaign_name'),
                'adgroup_id': dimensions.get('adgroup_id'),
                'adgroup_name': dimensions.get('adgroup_name'),
                'ad_id': ad_id,
                'stat_time_hour': stat_dt,
                'currency': metrics.get('currency'),
                'raw_data': record,  # Store complete API response
                'updated_at': get_current_utc_time()
            }

            # Map all metrics
            metric_fields = [
                'impressions', 'clicks', 'ctr', 'spend', 'cpc', 'cpm',
                'conversion', 'conversion_rate', 'cost_per_conversion', 'result',
                'real_time_conversion', 'real_time_cost_per_conversion',
                'real_time_conversion_rate', 'real_time_result',
                'secondary_goal_result', 'reach', 'frequency', 'cost_per_1000_reached',
                'gross_impressions', 'video_play_actions', 'video_watched_2s',
                'video_watched_6s', 'engaged_view', 'engaged_view_15s',
                'engagements', 'follows', 'likes', 'comments', 'shares',
                'profile_visits', 'anchor_clicks', 'app_install',
                'real_time_app_install', 'registration', 'total_registration',
                'complete_payment', 'total_purchase_value', 'purchase',
                'total_purchase', 'app_event_add_to_cart',
                'total_app_event_add_to_cart', 'total_app_event_add_to_cart_value',
                'checkout', 'total_checkout', 'total_checkout_value',
                'view_content', 'total_view_content', 'total_view_content_value',
                'total_landing_page_view', 'cash_spend', 'voucher_spend'
            ]

            for field in metric_fields:
                value = metrics.get(field)
                if value is not None:
                    perf_record[field] = value

            # Upsert performance record
            stmt = insert(HourlyPerformance).values(**perf_record)
            stmt = stmt.on_conflict_do_update(
                index_elements=['ad_id', 'stat_time_hour'],
                set_={k: getattr(stmt.excluded, k) for k in perf_record.keys()
                      if k not in ['ad_id', 'stat_time_hour']}
            )

            self.db.execute(stmt)
            return True

        return self._execute_with_retry(_do_sync, max_retries=3)

    def sync_hourly_performance(
        self,
        advertiser_id: str,
        start_datetime: str,
        end_datetime: str
    ) -> Dict[str, Any]:
        """
        Sync hourly performance data for an advertiser

        Improvements:
        1. Real-time database insertion (per batch)
        2. Detailed logging with timing
        3. Redis progress tracking
        4. Retry mechanism with exponential backoff
        5. Failed items tracking
        6. Store raw_data field

        Args:
            advertiser_id: Advertiser ID
            start_datetime: Start datetime (format: YYYY-MM-DD HH:00:00)
            end_datetime: End datetime (format: YYYY-MM-DD HH:00:00)

        Returns:
            Sync result summary

        Raises:
            ValueError: If time range exceeds 12 hours
        """
        sync_type = 'hourly_performance'

        try:
            # Validate time range
            start_dt = datetime.strptime(start_datetime, '%Y-%m-%d %H:00:00')
            end_dt = datetime.strptime(end_datetime, '%Y-%m-%d %H:00:00')
            time_diff_hours = (end_dt - start_dt).total_seconds() / 3600

            if time_diff_hours > 12:
                raise ValueError("Time range cannot exceed 12 hours")

            start_time = time.time()
            logger.info(
                f"[{sync_type}] Starting sync for advertiser {advertiser_id} "
                f"from {start_datetime} to {end_datetime}"
            )

            # Fetch performance data from API with retry
            try:
                performance_data = self._fetch_with_retry(
                    lambda: self.client.get_hourly_ad_performance(
                        advertiser_id=advertiser_id,
                        start_datetime=start_datetime,
                        end_datetime=end_datetime
                    )
                )
            except Exception as e:
                logger.error(f"[{sync_type}] Failed to fetch performance data: {e}")
                self.progress_manager.record_error(
                    sync_type, advertiser_id, str(e),
                    {'start': start_datetime, 'end': end_datetime}
                )
                raise

            if not performance_data:
                logger.warning(f"[{sync_type}] No performance data found for advertiser {advertiser_id}")
                return {
                    'success': True,
                    'synced_count': 0,
                    'total_count': 0,
                    'time_range': {
                        'start': start_datetime,
                        'end': end_datetime
                    }
                }

            # Process performance data in batches
            total_synced = 0
            failed_items = []
            batch_size = 100
            total_records = len(performance_data)

            logger.info(f"[{sync_type}] Processing {total_records} performance records")

            for i in range(0, total_records, batch_size):
                batch_start_time = time.time()
                batch = performance_data[i:i + batch_size]
                batch_num = (i // batch_size) + 1
                total_batches = (total_records + batch_size - 1) // batch_size

                logger.info(f"[{sync_type}] Processing batch {batch_num}/{total_batches}")

                # Process each record in the batch
                batch_synced = 0
                for record in batch:
                    try:
                        success = self._sync_single_performance(record, advertiser_id)
                        if success:
                            batch_synced += 1
                            total_synced += 1
                    except Exception as e:
                        dimensions = record.get('dimensions', {})
                        ad_id = dimensions.get('ad_id', 'unknown')
                        stat_time = dimensions.get('stat_time_hour', 'unknown')
                        record_id = f"{ad_id}_{stat_time}"

                        logger.error(f"[{sync_type}] Failed to sync performance record {record_id}: {e}")
                        failed_items.append(record_id)

                        # Record failed item in Redis
                        self.progress_manager.add_failed_item(
                            sync_type, advertiser_id, record_id, str(e), retry_count=3
                        )

                # Commit this batch
                try:
                    self.db.commit()
                    batch_elapsed = time.time() - batch_start_time
                    logger.info(
                        f"[{sync_type}] Batch {batch_num}/{total_batches} completed: "
                        f"{batch_synced}/{len(batch)} records synced, "
                        f"{batch_elapsed:.2f}s elapsed"
                    )
                except Exception as e:
                    logger.error(f"[{sync_type}] Failed to commit batch {batch_num}: {e}")
                    self.db.rollback()
                    raise

            total_elapsed = time.time() - start_time
            logger.info(
                f"[{sync_type}] Sync completed for advertiser {advertiser_id}: "
                f"{total_synced}/{total_records} records synced, {len(failed_items)} failed, "
                f"{total_elapsed:.2f}s elapsed"
            )

            return {
                'success': True,
                'synced_count': total_synced,
                'total_count': total_records,
                'failed_count': len(failed_items),
                'failed_items': failed_items,
                'time_range': {
                    'start': start_datetime,
                    'end': end_datetime
                }
            }

        except ValueError as e:
            logger.error(f"[{sync_type}] Validation error: {e}")
            raise
        except Exception as e:
            logger.error(f"[{sync_type}] Sync failed for advertiser {advertiser_id}: {e}")
            # Don't rollback - keep what we've synced
            raise

    def get_performance_summary(
        self,
        advertiser_id: str,
        start_date: str,
        end_date: str
    ) -> Dict[str, Any]:
        """
        Get performance summary for an advertiser

        Args:
            advertiser_id: Advertiser ID
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)

        Returns:
            Performance summary with aggregated metrics
        """
        try:
            from sqlalchemy import func

            start_dt = datetime.strptime(start_date, '%Y-%m-%d')
            end_dt = datetime.strptime(end_date, '%Y-%m-%d') + timedelta(days=1)

            # Query aggregated metrics
            result = self.db.query(
                func.sum(HourlyPerformance.impressions).label('total_impressions'),
                func.sum(HourlyPerformance.clicks).label('total_clicks'),
                func.sum(HourlyPerformance.spend).label('total_spend'),
                func.sum(HourlyPerformance.conversion).label('total_conversions'),
                func.count(HourlyPerformance.id).label('record_count')
            ).filter(
                HourlyPerformance.advertiser_id == advertiser_id,
                HourlyPerformance.stat_time_hour >= start_dt,
                HourlyPerformance.stat_time_hour < end_dt
            ).first()

            if not result or result.record_count == 0:
                return {
                    'advertiser_id': advertiser_id,
                    'date_range': {'start': start_date, 'end': end_date},
                    'metrics': {},
                    'record_count': 0
                }

            # Calculate derived metrics
            total_impressions = float(result.total_impressions or 0)
            total_clicks = float(result.total_clicks or 0)
            total_spend = float(result.total_spend or 0)
            total_conversions = float(result.total_conversions or 0)

            ctr = (total_clicks / total_impressions * 100) if total_impressions > 0 else 0
            cpc = (total_spend / total_clicks) if total_clicks > 0 else 0
            cpm = (total_spend / total_impressions * 1000) if total_impressions > 0 else 0
            cvr = (total_conversions / total_clicks * 100) if total_clicks > 0 else 0
            cpa = (total_spend / total_conversions) if total_conversions > 0 else 0

            return {
                'advertiser_id': advertiser_id,
                'date_range': {'start': start_date, 'end': end_date},
                'metrics': {
                    'impressions': int(total_impressions),
                    'clicks': int(total_clicks),
                    'spend': round(total_spend, 2),
                    'conversions': round(total_conversions, 2),
                    'ctr': round(ctr, 2),
                    'cpc': round(cpc, 4),
                    'cpm': round(cpm, 4),
                    'cvr': round(cvr, 2),
                    'cpa': round(cpa, 4)
                },
                'record_count': result.record_count
            }

        except Exception as e:
            logger.error(f"Error getting performance summary: {e}")
            raise
