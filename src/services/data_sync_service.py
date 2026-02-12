"""Data synchronization service for advertisers, campaigns, ad groups, and ads"""
import time
from typing import Dict, Any, List, Optional, Callable
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert
from ..models.models import Advertiser, Campaign, AdGroup, Ad, Creative, HourlyPerformance
from ..services.tiktok_client import TikTokAPIClient
from ..utils.logger import logger
from ..utils.helpers import parse_timestamp, get_current_utc_time
from ..utils.redis_client import redis_client, sync_progress_manager


class DataSyncService:
    """Service for syncing TikTok Ads data to database"""

    def __init__(self, db_session: Session, access_token: str):
        """
        Initialize data sync service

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


    def sync_advertiser_info(self, advertiser_ids: List[str]) -> Dict[str, Any]:
        """
        Sync advertiser information

        Args:
            advertiser_ids: List of advertiser IDs

        Returns:
            Sync result summary
        """
        try:
            logger.info(f"Syncing {len(advertiser_ids)} advertisers")

            # Fetch advertiser info from API
            advertisers_data = self.client.get_advertiser_info(advertiser_ids)

            synced_count = 0
            for adv_data in advertisers_data:
                try:
                    # Prepare advertiser data
                    advertiser_record = {
                        'advertiser_id': adv_data.get('advertiser_id'),
                        'advertiser_name': adv_data.get('name'),
                        'currency': adv_data.get('currency'),
                        'timezone': adv_data.get('timezone'),
                        'status': adv_data.get('status'),
                        'settlement_entity_id': adv_data.get('settlement_entity_id'),
                        'raw_data': adv_data,  # 存储完整API返回数据
                        'updated_at': get_current_utc_time()
                    }

                    # Handle timestamps
                    create_time = parse_timestamp(adv_data.get('create_time'))
                    if create_time:
                        advertiser_record['account_create_time'] = create_time

                    approved_time = parse_timestamp(adv_data.get('approved_time'))
                    if approved_time:
                        advertiser_record['account_approved_time'] = approved_time

                    # Upsert advertiser
                    stmt = insert(Advertiser).values(**advertiser_record)
                    stmt = stmt.on_conflict_do_update(
                        index_elements=['advertiser_id'],
                        set_={
                            'advertiser_name': stmt.excluded.advertiser_name,
                            'currency': stmt.excluded.currency,
                            'timezone': stmt.excluded.timezone,
                            'status': stmt.excluded.status,
                            'account_create_time': stmt.excluded.account_create_time,
                            'account_approved_time': stmt.excluded.account_approved_time,
                            'settlement_entity_id': stmt.excluded.settlement_entity_id,
                            'raw_data': stmt.excluded.raw_data,
                            'updated_at': stmt.excluded.updated_at
                        }
                    )

                    self.db.execute(stmt)
                    synced_count += 1

                except Exception as e:
                    logger.error(f"Error syncing advertiser {adv_data.get('advertiser_id')}: {e}")
                    continue

            self.db.commit()
            logger.info(f"Successfully synced {synced_count} advertisers")

            return {
                'success': True,
                'synced_count': synced_count,
                'total_count': len(advertiser_ids)
            }

        except Exception as e:
            self.db.rollback()
            logger.error(f"Advertiser sync failed: {e}")
            raise

    def sync_campaigns(self, advertiser_id: str) -> Dict[str, Any]:
        """
        Sync all campaigns for an advertiser

        Improvements:
        1. Real-time database insertion (per page)
        2. Detailed logging with timing
        3. Redis progress tracking
        4. Resume from checkpoint
        5. Retry mechanism with exponential backoff
        6. Failed items tracking

        Args:
            advertiser_id: Advertiser ID

        Returns:
            Sync result summary
        """
        sync_type = 'campaigns'

        try:
            # Check for existing progress (resume capability)
            progress = self.progress_manager.get_progress(sync_type, advertiser_id)
            start_page = progress.get('page', 1) if progress else 1
            total_synced = progress.get('total_synced', 0) if progress else 0

            logger.info(
                f"[{sync_type}] Starting sync for advertiser {advertiser_id} "
                f"from page {start_page}"
            )

            page = start_page
            page_size = 100
            failed_items = []
            total_page = None
            total_number = None

            while True:
                page_start_time = time.time()

                # Log with progress info
                if total_page:
                    progress_pct = (page / total_page * 100)
                    logger.info(
                        f"[{sync_type}] Fetching page {page}/{total_page} ({progress_pct:.1f}%) "
                        f"for advertiser {advertiser_id}"
                    )
                else:
                    logger.info(f"[{sync_type}] Fetching page {page} for advertiser {advertiser_id}")

                # Fetch one page with retry
                try:
                    response = self._fetch_with_retry(
                        lambda: self.client.get_campaigns(
                            advertiser_id=advertiser_id,
                            page=page,
                            page_size=page_size
                        )
                    )
                except Exception as e:
                    logger.error(f"[{sync_type}] Failed to fetch page {page}: {e}")
                    self.progress_manager.record_error(
                        sync_type, advertiser_id, str(e),
                        {'page': page, 'total_synced': total_synced}
                    )
                    raise

                # Extract pagination info from first page
                page_info = response.get('page_info', {})
                if not total_page and page_info:
                    total_page = page_info.get('total_page', None)
                    total_number = page_info.get('total_number', None)
                    if total_page and total_number:
                        logger.info(
                            f"[{sync_type}] Total {total_number} items across {total_page} pages"
                        )

                campaigns = response.get('list', [])
                if not campaigns:
                    logger.info(f"[{sync_type}] No more data on page {page}")
                    break

                # Process and insert each campaign immediately
                page_synced = 0
                for campaign_data in campaigns:
                    try:
                        success = self._sync_single_campaign(campaign_data, advertiser_id)
                        if success:
                            page_synced += 1
                            total_synced += 1
                    except Exception as e:
                        campaign_id = campaign_data.get('campaign_id', 'unknown')
                        logger.error(f"[{sync_type}] Failed to sync campaign {campaign_id}: {e}")
                        failed_items.append(campaign_id)

                        # Record failed item in Redis
                        self.progress_manager.add_failed_item(
                            sync_type, advertiser_id, campaign_id, str(e), retry_count=3
                        )

                # Commit this page
                try:
                    self.db.commit()
                except Exception as e:
                    logger.error(f"[{sync_type}] Failed to commit page {page}: {e}")
                    self.db.rollback()
                    raise

                # Update progress in Redis
                page_elapsed = time.time() - page_start_time
                self.progress_manager.save_progress(
                    sync_type, advertiser_id,
                    {
                        'page': page,
                        'total_page': total_page,
                        'total_synced': total_synced,
                        'total_number': total_number,
                        'failed_count': len(failed_items)
                    }
                )

                # Calculate and log progress with percentage
                page_progress_pct = (page / total_page * 100) if total_page else 0
                items_progress_pct = (total_synced / total_number * 100) if total_number else 0

                logger.info(
                    f"[{sync_type}] Page {page}/{total_page if total_page else '?'} completed: "
                    f"{page_synced}/{len(campaigns)} items synced, "
                    f"{page_elapsed:.2f}s elapsed | "
                    f"Progress: {page_progress_pct:.1f}% (pages), "
                    f"{items_progress_pct:.1f}% (items, {total_synced}/{total_number if total_number else '?'})"
                )

                # Check if we've reached the last page
                if total_page and page >= total_page:
                    logger.info(f"[{sync_type}] Reached last page {page}/{total_page}")
                    break

                page += 1

            # Clear progress after successful completion
            self.progress_manager.clear_progress(sync_type, advertiser_id)

            logger.info(
                f"[{sync_type}] Sync completed for advertiser {advertiser_id}: "
                f"{total_synced} total synced, {len(failed_items)} failed"
            )

            return {
                'success': True,
                'synced_count': total_synced,
                'failed_count': len(failed_items),
                'failed_items': failed_items
            }

        except Exception as e:
            logger.error(f"[{sync_type}] Sync failed for advertiser {advertiser_id}: {e}")
            # Don't rollback - keep what we've synced
            raise

    def _sync_single_campaign(self, campaign_data: Dict[str, Any], advertiser_id: str) -> bool:
        """
        Sync single campaign with retry

        Args:
            campaign_data: Campaign data from API
            advertiser_id: Advertiser ID

        Returns:
            True if successful

        Raises:
            Exception: If all retries fail
        """
        def _do_sync():
            campaign_record = {
                'campaign_id': campaign_data.get('campaign_id'),
                'campaign_name': campaign_data.get('campaign_name'),
                'advertiser_id': advertiser_id,
                'campaign_type': campaign_data.get('campaign_type'),
                'campaign_budget_mode': campaign_data.get('budget_mode'),
                'campaign_objective': campaign_data.get('objective'),
                'campaign_objective_type': campaign_data.get('objective_type'),
                'campaign_product_source': campaign_data.get('campaign_product_source'),
                'campaign_operation_status': campaign_data.get('operation_status'),
                'campaign_secondary_status': campaign_data.get('secondary_status'),
                'budget': campaign_data.get('budget'),
                'raw_data': campaign_data,
                'updated_at': get_current_utc_time()
            }

            # Handle timestamps
            create_time = parse_timestamp(campaign_data.get('create_time'))
            if create_time:
                campaign_record['campaign_create_time'] = create_time

            modify_time = parse_timestamp(campaign_data.get('modify_time'))
            if modify_time:
                campaign_record['campaign_modify_time'] = modify_time

            # Upsert campaign
            stmt = insert(Campaign).values(**campaign_record)
            stmt = stmt.on_conflict_do_update(
                index_elements=['campaign_id'],
                set_={k: getattr(stmt.excluded, k) for k in campaign_record.keys() if k != 'campaign_id'}
            )

            self.db.execute(stmt)
            return True

        return self._execute_with_retry(_do_sync, max_retries=3)

    def _sync_single_adgroup(self, adgroup_data: Dict[str, Any], advertiser_id: str) -> bool:
        """
        Sync single ad group with retry

        Args:
            adgroup_data: Ad group data from API
            advertiser_id: Advertiser ID

        Returns:
            True if successful

        Raises:
            Exception: If all retries fail
        """
        def _do_sync():
            adgroup_record = {
                'adgroup_id': adgroup_data.get('adgroup_id'),
                'adgroup_name': adgroup_data.get('adgroup_name'),
                'campaign_id': adgroup_data.get('campaign_id'),
                'advertiser_id': advertiser_id,
                'shopping_ads_type': adgroup_data.get('shopping_ads_type'),
                'adgroup_product_source': adgroup_data.get('adgroup_product_source'),
                'adgroup_budget_mode': adgroup_data.get('budget_mode'),
                'adgroup_schedule_type': adgroup_data.get('schedule_type'),
                'adgroup_placements': str(adgroup_data.get('placements', [])),
                'adgroup_operation_status': adgroup_data.get('operation_status'),
                'adgroup_secondary_status': adgroup_data.get('secondary_status'),
                'adgroup_billing_event': adgroup_data.get('billing_event'),
                'adgroup_promotion_type': adgroup_data.get('promotion_type'),
                'adgroup_optimization_goal': adgroup_data.get('optimization_goal'),
                'budget': adgroup_data.get('budget'),
                'bid_price': adgroup_data.get('bid_price'),
                'raw_data': adgroup_data,
                'updated_at': get_current_utc_time()
            }

            # Handle timestamps
            create_time = parse_timestamp(adgroup_data.get('create_time'))
            if create_time:
                adgroup_record['adgroup_create_time'] = create_time

            modify_time = parse_timestamp(adgroup_data.get('modify_time'))
            if modify_time:
                adgroup_record['adgroup_modify_time'] = modify_time

            # Upsert ad group
            stmt = insert(AdGroup).values(**adgroup_record)
            stmt = stmt.on_conflict_do_update(
                index_elements=['adgroup_id'],
                set_={k: getattr(stmt.excluded, k) for k in adgroup_record.keys() if k != 'adgroup_id'}
            )

            self.db.execute(stmt)
            return True

        return self._execute_with_retry(_do_sync, max_retries=3)

    def sync_adgroups(self, advertiser_id: str) -> Dict[str, Any]:
        """
        Sync all ad groups for an advertiser

        Improvements:
        1. Real-time database insertion (per page)
        2. Detailed logging with timing
        3. Redis progress tracking
        4. Resume from checkpoint
        5. Retry mechanism with exponential backoff
        6. Failed items tracking

        Args:
            advertiser_id: Advertiser ID

        Returns:
            Sync result summary
        """
        sync_type = 'adgroups'

        try:
            # Check for existing progress (resume capability)
            progress = self.progress_manager.get_progress(sync_type, advertiser_id)
            start_page = progress.get('page', 1) if progress else 1
            total_synced = progress.get('total_synced', 0) if progress else 0

            logger.info(
                f"[{sync_type}] Starting sync for advertiser {advertiser_id} "
                f"from page {start_page}"
            )

            page = start_page
            page_size = 100
            failed_items = []
            total_page = None
            total_number = None

            while True:
                page_start_time = time.time()

                # Log with progress info
                if total_page:
                    progress_pct = (page / total_page * 100)
                    logger.info(
                        f"[{sync_type}] Fetching page {page}/{total_page} ({progress_pct:.1f}%) "
                        f"for advertiser {advertiser_id}"
                    )
                else:
                    logger.info(f"[{sync_type}] Fetching page {page} for advertiser {advertiser_id}")

                # Fetch one page with retry
                try:
                    response = self._fetch_with_retry(
                        lambda: self.client.get_adgroups(
                            advertiser_id=advertiser_id,
                            page=page,
                            page_size=page_size
                        )
                    )
                except Exception as e:
                    logger.error(f"[{sync_type}] Failed to fetch page {page}: {e}")
                    self.progress_manager.record_error(
                        sync_type, advertiser_id, str(e),
                        {'page': page, 'total_synced': total_synced}
                    )
                    raise

                # Extract pagination info from first page
                page_info = response.get('page_info', {})
                if not total_page and page_info:
                    total_page = page_info.get('total_page', None)
                    total_number = page_info.get('total_number', None)
                    if total_page and total_number:
                        logger.info(
                            f"[{sync_type}] Total {total_number} items across {total_page} pages"
                        )

                adgroups = response.get('list', [])
                if not adgroups:
                    logger.info(f"[{sync_type}] No more data on page {page}")
                    break

                # Process and insert each ad group immediately
                page_synced = 0
                for adgroup_data in adgroups:
                    try:
                        success = self._sync_single_adgroup(adgroup_data, advertiser_id)
                        if success:
                            page_synced += 1
                            total_synced += 1
                    except Exception as e:
                        adgroup_id = adgroup_data.get('adgroup_id', 'unknown')
                        logger.error(f"[{sync_type}] Failed to sync ad group {adgroup_id}: {e}")
                        failed_items.append(adgroup_id)

                        # Record failed item in Redis
                        self.progress_manager.add_failed_item(
                            sync_type, advertiser_id, adgroup_id, str(e), retry_count=3
                        )

                # Commit this page
                try:
                    self.db.commit()
                except Exception as e:
                    logger.error(f"[{sync_type}] Failed to commit page {page}: {e}")
                    self.db.rollback()
                    raise

                # Update progress in Redis
                page_elapsed = time.time() - page_start_time
                self.progress_manager.save_progress(
                    sync_type, advertiser_id,
                    {
                        'page': page,
                        'total_page': total_page,
                        'total_synced': total_synced,
                        'total_number': total_number,
                        'failed_count': len(failed_items)
                    }
                )

                # Calculate and log progress with percentage
                page_progress_pct = (page / total_page * 100) if total_page else 0
                items_progress_pct = (total_synced / total_number * 100) if total_number else 0

                logger.info(
                    f"[{sync_type}] Page {page}/{total_page if total_page else '?'} completed: "
                    f"{page_synced}/{len(adgroups)} items synced, "
                    f"{page_elapsed:.2f}s elapsed | "
                    f"Progress: {page_progress_pct:.1f}% (pages), "
                    f"{items_progress_pct:.1f}% (items, {total_synced}/{total_number if total_number else '?'})"
                )

                # Check if we've reached the last page
                if total_page and page >= total_page:
                    logger.info(f"[{sync_type}] Reached last page {page}/{total_page}")
                    break

                page += 1

            # Clear progress after successful completion
            self.progress_manager.clear_progress(sync_type, advertiser_id)

            logger.info(
                f"[{sync_type}] Sync completed for advertiser {advertiser_id}: "
                f"{total_synced} total synced, {len(failed_items)} failed"
            )

            return {
                'success': True,
                'synced_count': total_synced,
                'failed_count': len(failed_items),
                'failed_items': failed_items
            }

        except Exception as e:
            logger.error(f"[{sync_type}] Sync failed for advertiser {advertiser_id}: {e}")
            # Don't rollback - keep what we've synced
            raise

    def _sync_single_ad(self, ad_data: Dict[str, Any], advertiser_id: str) -> bool:
        """
        Sync single ad with retry

        Args:
            ad_data: Ad data from API
            advertiser_id: Advertiser ID

        Returns:
            True if successful

        Raises:
            Exception: If all retries fail
        """
        def _do_sync():
            ad_record = {
                'ad_id': ad_data.get('ad_id'),
                'ad_name': ad_data.get('ad_name'),
                'adgroup_id': ad_data.get('adgroup_id'),
                'campaign_id': ad_data.get('campaign_id'),
                'advertiser_id': advertiser_id,
                'ad_text': ad_data.get('ad_text'),
                'call_to_action': ad_data.get('call_to_action'),
                'landing_page_url': ad_data.get('landing_page_url'),
                'display_name': ad_data.get('display_name'),
                'operation_status': ad_data.get('operation_status'),
                'secondary_status': ad_data.get('secondary_status'),
                'ad_format': ad_data.get('ad_format'),  # SINGLE_IMAGE, SINGLE_VIDEO, LIVE_CONTENT, CAROUSEL_ADS, CATALOG_CAROUSEL
                'raw_data': ad_data,
                'updated_at': get_current_utc_time()
            }

            # Extract image_ids and video_id from raw data
            if ad_data.get('creatives'):
                creatives = ad_data.get('creatives', [])
                image_ids = []
                video_id = None

                for creative in creatives:
                    if creative.get('image_ids'):
                        image_ids.extend(creative.get('image_ids', []))
                    if creative.get('video_id'):
                        video_id = creative.get('video_id')

                if image_ids:
                    ad_record['image_ids'] = list(set(image_ids))
                if video_id:
                    ad_record['video_id'] = video_id

            # Also check top-level fields
            if not ad_record.get('image_ids') and ad_data.get('image_ids'):
                ad_record['image_ids'] = ad_data.get('image_ids')
            if not ad_record.get('video_id') and ad_data.get('video_id'):
                ad_record['video_id'] = ad_data.get('video_id')

            # Handle timestamps
            create_time = parse_timestamp(ad_data.get('create_time'))
            if create_time:
                ad_record['create_time'] = create_time

            modify_time = parse_timestamp(ad_data.get('modify_time'))
            if modify_time:
                ad_record['modify_time'] = modify_time

            # Upsert ad
            stmt = insert(Ad).values(**ad_record)
            stmt = stmt.on_conflict_do_update(
                index_elements=['ad_id'],
                set_={k: getattr(stmt.excluded, k) for k in ad_record.keys() if k != 'ad_id'}
            )

            self.db.execute(stmt)
            return True

        return self._execute_with_retry(_do_sync, max_retries=3)

    def sync_ads(self, advertiser_id: str) -> Dict[str, Any]:
        """
        Sync all ads for an advertiser

        Improvements:
        1. Real-time database insertion (per page)
        2. Detailed logging with timing
        3. Redis progress tracking
        4. Resume from checkpoint
        5. Retry mechanism with exponential backoff
        6. Failed items tracking

        Args:
            advertiser_id: Advertiser ID

        Returns:
            Sync result summary
        """
        sync_type = 'ads'

        try:
            # Check for existing progress (resume capability)
            progress = self.progress_manager.get_progress(sync_type, advertiser_id)
            start_page = progress.get('page', 1) if progress else 1
            total_synced = progress.get('total_synced', 0) if progress else 0

            logger.info(
                f"[{sync_type}] Starting sync for advertiser {advertiser_id} "
                f"from page {start_page}"
            )

            page = start_page
            page_size = 100
            failed_items = []
            total_page = None
            total_number = None

            while True:
                page_start_time = time.time()

                # Log with progress info
                if total_page:
                    progress_pct = (page / total_page * 100)
                    logger.info(
                        f"[{sync_type}] Fetching page {page}/{total_page} ({progress_pct:.1f}%) "
                        f"for advertiser {advertiser_id}"
                    )
                else:
                    logger.info(f"[{sync_type}] Fetching page {page} for advertiser {advertiser_id}")

                # Fetch one page with retry
                try:
                    response = self._fetch_with_retry(
                        lambda: self.client.get_ads(
                            advertiser_id=advertiser_id,
                            page=page,
                            page_size=page_size
                        )
                    )
                except Exception as e:
                    logger.error(f"[{sync_type}] Failed to fetch page {page}: {e}")
                    self.progress_manager.record_error(
                        sync_type, advertiser_id, str(e),
                        {'page': page, 'total_synced': total_synced}
                    )
                    raise

                # Extract pagination info from first page
                page_info = response.get('page_info', {})
                if not total_page and page_info:
                    total_page = page_info.get('total_page', None)
                    total_number = page_info.get('total_number', None)
                    if total_page and total_number:
                        logger.info(
                            f"[{sync_type}] Total {total_number} items across {total_page} pages"
                        )

                ads = response.get('list', [])
                if not ads:
                    logger.info(f"[{sync_type}] No more data on page {page}")
                    break

                # Process and insert each ad immediately
                page_synced = 0
                for ad_data in ads:
                    try:
                        success = self._sync_single_ad(ad_data, advertiser_id)
                        if success:
                            page_synced += 1
                            total_synced += 1
                    except Exception as e:
                        ad_id = ad_data.get('ad_id', 'unknown')
                        logger.error(f"[{sync_type}] Failed to sync ad {ad_id}: {e}")
                        failed_items.append(ad_id)

                        # Record failed item in Redis
                        self.progress_manager.add_failed_item(
                            sync_type, advertiser_id, ad_id, str(e), retry_count=3
                        )

                # Commit this page
                try:
                    self.db.commit()
                except Exception as e:
                    logger.error(f"[{sync_type}] Failed to commit page {page}: {e}")
                    self.db.rollback()
                    raise

                # Update progress in Redis
                page_elapsed = time.time() - page_start_time
                self.progress_manager.save_progress(
                    sync_type, advertiser_id,
                    {
                        'page': page,
                        'total_page': total_page,
                        'total_synced': total_synced,
                        'total_number': total_number,
                        'failed_count': len(failed_items)
                    }
                )

                # Calculate and log progress with percentage
                page_progress_pct = (page / total_page * 100) if total_page else 0
                items_progress_pct = (total_synced / total_number * 100) if total_number else 0

                logger.info(
                    f"[{sync_type}] Page {page}/{total_page if total_page else '?'} completed: "
                    f"{page_synced}/{len(ads)} items synced, "
                    f"{page_elapsed:.2f}s elapsed | "
                    f"Progress: {page_progress_pct:.1f}% (pages), "
                    f"{items_progress_pct:.1f}% (items, {total_synced}/{total_number if total_number else '?'})"
                )

                # Check if we've reached the last page
                if total_page and page >= total_page:
                    logger.info(f"[{sync_type}] Reached last page {page}/{total_page}")
                    break

                page += 1

            # Clear progress after successful completion
            self.progress_manager.clear_progress(sync_type, advertiser_id)

            logger.info(
                f"[{sync_type}] Sync completed for advertiser {advertiser_id}: "
                f"{total_synced} total synced, {len(failed_items)} failed"
            )

            return {
                'success': True,
                'synced_count': total_synced,
                'failed_count': len(failed_items),
                'failed_items': failed_items
            }

        except Exception as e:
            logger.error(f"[{sync_type}] Sync failed for advertiser {advertiser_id}: {e}")
            # Don't rollback - keep what we've synced
            raise

    def _sync_single_creative(self, creative_data: Dict[str, Any], advertiser_id: str) -> bool:
        """
        Sync single creative with retry

        Args:
            creative_data: Creative data from API
            advertiser_id: Advertiser ID

        Returns:
            True if successful

        Raises:
            Exception: If all retries fail
        """
        def _do_sync():
            # Extract asset/creative info
            asset_id = creative_data.get('image_id') or creative_data.get('video_id')
            if not asset_id:
                return False

            # Determine creative type
            creative_type = None
            if creative_data.get('image_id'):
                creative_type = 'image'
            elif creative_data.get('video_id'):
                creative_type = 'video'

            # Get ad_id, set to None if empty
            ad_id = creative_data.get('ad_id')
            if not ad_id:
                ad_id = None

            creative_record = {
                'asset_id': asset_id,
                'ad_id': ad_id,
                'advertiser_id': advertiser_id,
                'type': creative_type,
                'raw_data': creative_data,
                'updated_at': get_current_utc_time()
            }

            # Handle image URL
            if creative_data.get('image_url'):
                creative_record['image_url'] = creative_data.get('image_url')
            elif creative_data.get('image_urls'):
                image_urls = creative_data.get('image_urls', [])
                if image_urls:
                    creative_record['image_url'] = image_urls[0] if len(image_urls) == 1 else str(image_urls)

            # Handle video URL
            if creative_data.get('video_url'):
                creative_record['video_url'] = creative_data.get('video_url')

            if creative_data.get('preview_url'):
                creative_record['video_url'] = creative_data.get('preview_url')

            if creative_data.get('video_cover_url'):
                creative_record['image_url'] = creative_data.get('video_cover_url')

            # Handle timestamps
            create_time = parse_timestamp(creative_data.get('create_time'))
            if create_time:
                creative_record['asset_create_time'] = create_time

            # Upsert creative
            stmt = insert(Creative).values(**creative_record)
            stmt = stmt.on_conflict_do_update(
                index_elements=['asset_id'],
                set_={k: getattr(stmt.excluded, k) for k in creative_record.keys() if k != 'asset_id'}
            )

            self.db.execute(stmt)
            return True

        return self._execute_with_retry(_do_sync, max_retries=3)

    def _sync_image_creatives(
        self,
        advertiser_id: str,
        image_ids: List[str],
        sync_type: str = 'creatives'
    ) -> Dict[str, Any]:
        """
        Sync image creatives for an advertiser

        Args:
            advertiser_id: Advertiser ID
            image_ids: List of image IDs to sync
            sync_type: Sync type for logging (default: 'creatives')

        Returns:
            {
                'synced_count': int,
                'failed_items': List[str],
                'elapsed_time': float
            }
        """
        if not image_ids:
            return {
                'synced_count': 0,
                'failed_items': [],
                'elapsed_time': 0
            }

        logger.info(f"[{sync_type}][image] Starting sync of {len(image_ids)} image creatives")
        image_start_time = time.time()
        batch_size = 50  # API batch size
        image_batches = (len(image_ids) + batch_size - 1) // batch_size  # Total batches
        current_batch = 0
        synced_count = 0
        failed_items = []

        try:
            # get_creatives_by_image_ids returns an iterator
            for creative_data in self.client.get_creatives_by_image_ids(
                advertiser_id=advertiser_id,
                image_ids=image_ids
            ):
                try:
                    success = self._sync_single_creative(creative_data, advertiser_id)
                    if success:
                        synced_count += 1

                        # Log progress every batch (50 items)
                        if synced_count % batch_size == 0:
                            current_batch = synced_count // batch_size
                            elapsed = time.time() - image_start_time
                            progress_pct = (current_batch / image_batches * 100)
                            items_pct = (synced_count / len(image_ids) * 100)

                            logger.info(
                                f"[{sync_type}][image] Batch {current_batch}/{image_batches} completed: "
                                f"{batch_size} items synced, {elapsed:.2f}s elapsed | "
                                f"Progress: {progress_pct:.1f}% (batches), "
                                f"{items_pct:.1f}% (items, {synced_count}/{len(image_ids)})"
                            )
                except Exception as e:
                    asset_id = creative_data.get('image_id', 'unknown')
                    logger.error(f"[{sync_type}][image] Failed to sync creative {asset_id}: {e}")
                    failed_items.append(asset_id)

                    # Record failed item in Redis
                    self.progress_manager.add_failed_item(
                        sync_type, advertiser_id, asset_id, str(e), retry_count=3
                    )

            # Commit image creatives
            self.db.commit()

            image_elapsed = time.time() - image_start_time
            avg_time = (image_elapsed / synced_count) if synced_count > 0 else 0
            logger.info(
                f"[{sync_type}][image] Completed: {synced_count}/{len(image_ids)} image creatives synced "
                f"in {image_elapsed:.2f}s (avg {avg_time:.2f}s per item)"
            )

            return {
                'synced_count': synced_count,
                'failed_items': failed_items,
                'elapsed_time': image_elapsed
            }

        except Exception as e:
            logger.error(f"[{sync_type}][image] Failed to sync image creatives: {e}")
            self.db.rollback()
            raise

    def _sync_video_creatives(
        self,
        advertiser_id: str,
        video_ids: List[str],
        sync_type: str = 'creatives'
    ) -> Dict[str, Any]:
        """
        Sync video creatives for an advertiser

        Args:
            advertiser_id: Advertiser ID
            video_ids: List of video IDs to sync
            sync_type: Sync type for logging (default: 'creatives')

        Returns:
            {
                'synced_count': int,
                'failed_items': List[str],
                'elapsed_time': float
            }
        """
        if not video_ids:
            return {
                'synced_count': 0,
                'failed_items': [],
                'elapsed_time': 0
            }

        logger.info(f"[{sync_type}][video] Starting sync of {len(video_ids)} video creatives")
        video_start_time = time.time()
        batch_size = 50  # API batch size
        video_batches = (len(video_ids) + batch_size - 1) // batch_size  # Total batches
        current_batch = 0
        synced_count = 0
        failed_items = []

        try:
            # get_video_creatives_by_video_ids returns an iterator
            for creative_data in self.client.get_video_creatives_by_video_ids(
                advertiser_id=advertiser_id,
                video_ids=video_ids
            ):
                try:
                    success = self._sync_single_creative(creative_data, advertiser_id)
                    if success:
                        synced_count += 1

                        # Log progress every batch (50 items)
                        if synced_count % batch_size == 0:
                            current_batch = synced_count // batch_size
                            elapsed = time.time() - video_start_time
                            progress_pct = (current_batch / video_batches * 100)
                            items_pct = (synced_count / len(video_ids) * 100)

                            logger.info(
                                f"[{sync_type}][video] Batch {current_batch}/{video_batches} completed: "
                                f"{batch_size} items synced, {elapsed:.2f}s elapsed | "
                                f"Progress: {progress_pct:.1f}% (batches), "
                                f"{items_pct:.1f}% (items, {synced_count}/{len(video_ids)})"
                            )
                except Exception as e:
                    asset_id = creative_data.get('video_id', 'unknown')
                    logger.error(f"[{sync_type}][video] Failed to sync creative {asset_id}: {e}")
                    failed_items.append(asset_id)

                    # Record failed item in Redis
                    self.progress_manager.add_failed_item(
                        sync_type, advertiser_id, asset_id, str(e), retry_count=3
                    )

            # Commit video creatives
            self.db.commit()

            video_elapsed = time.time() - video_start_time
            avg_time = (video_elapsed / synced_count) if synced_count > 0 else 0
            logger.info(
                f"[{sync_type}][video] Completed: {synced_count}/{len(video_ids)} video creatives synced "
                f"in {video_elapsed:.2f}s (avg {avg_time:.2f}s per item)"
            )

            return {
                'synced_count': synced_count,
                'failed_items': failed_items,
                'elapsed_time': video_elapsed
            }

        except Exception as e:
            logger.error(f"[{sync_type}][video] Failed to sync video creatives: {e}")
            self.db.rollback()
            raise

    def sync_creatives(self, advertiser_id: str) -> Dict[str, Any]:
        """
        Sync all creatives/assets for an advertiser by querying tt_ads table first

        Strategy:
        1. Query tt_ads table to get image_ids (from SINGLE_IMAGE ads) and video_ids (from SINGLE_VIDEO ads)
        2. Use _sync_image_creatives to fetch and sync image creatives
        3. Use _sync_video_creatives to fetch and sync video creatives

        Features:
        1. Real-time database insertion
        2. Detailed logging with timing
        3. Redis progress tracking
        4. Failed items tracking
        5. Filter by ad_format to only sync relevant creatives

        Args:
            advertiser_id: Advertiser ID

        Returns:
            Sync result summary
        """
        sync_type = 'creatives'
        start_time = time.time()

        try:
            from ..models.models import Ad
            from sqlalchemy import func

            logger.info(f"[{sync_type}] Starting creatives sync for advertiser {advertiser_id}")

            # Step 1: Query tt_ads to get all image_ids and video_ids using database aggregation
            logger.info(f"[{sync_type}] Querying tt_ads for image_ids and video_ids with ad_format filter")

            # Query unique image_ids from JSONB array (only SINGLE_IMAGE format)
            image_ids_query = self.db.query(
                func.jsonb_array_elements_text(Ad.image_ids).label('image_id')
            ).filter(
                Ad.advertiser_id == advertiser_id,
                Ad.image_ids.isnot(None),
                Ad.ad_format == 'SINGLE_IMAGE'
            ).distinct()

            all_image_ids = [row.image_id for row in image_ids_query.all()]

            # Query unique video_ids (only SINGLE_VIDEO format)
            video_ids_query = self.db.query(Ad.video_id).filter(
                Ad.advertiser_id == advertiser_id,
                Ad.video_id.isnot(None),
                Ad.ad_format == 'SINGLE_VIDEO'
            ).distinct()

            all_video_ids = [row.video_id for row in video_ids_query.all()]

            total_creatives = len(all_image_ids) + len(all_video_ids)

            logger.info(
                f"[{sync_type}] Found {len(all_image_ids)} unique image IDs (SINGLE_IMAGE) "
                f"and {len(all_video_ids)} unique video IDs (SINGLE_VIDEO), total: {total_creatives}"
            )

            if total_creatives == 0:
                logger.info(f"[{sync_type}] No creatives to sync for advertiser {advertiser_id}")
                return {
                    'success': True,
                    'synced_count': 0,
                    'failed_count': 0,
                    'failed_items': []
                }

            # Step 2: Sync image creatives
            image_result = self._sync_image_creatives(advertiser_id, all_image_ids, sync_type)

            # Step 3: Sync video creatives
            video_result = self._sync_video_creatives(advertiser_id, all_video_ids, sync_type)

            # Aggregate results
            total_synced = image_result['synced_count'] + video_result['synced_count']
            failed_items = image_result['failed_items'] + video_result['failed_items']
            total_elapsed = time.time() - start_time

            # Clear progress after successful completion
            self.progress_manager.clear_progress(sync_type, advertiser_id)

            success_rate = ((total_synced - len(failed_items)) / total_synced * 100) if total_synced > 0 else 0
            avg_time = (total_elapsed / total_synced) if total_synced > 0 else 0

            logger.info(
                f"[{sync_type}] Sync completed for advertiser {advertiser_id}: "
                f"{total_synced}/{total_creatives} total synced ({success_rate:.1f}% success rate), "
                f"{len(failed_items)} failed in {total_elapsed:.2f}s "
                f"(avg {avg_time:.2f}s per item)"
            )

            return {
                'success': True,
                'synced_count': total_synced,
                'failed_count': len(failed_items),
                'failed_items': failed_items
            }

        except Exception as e:
            logger.error(f"[{sync_type}] Sync failed for advertiser {advertiser_id}: {e}")
            # Don't rollback - keep what we've synced
            raise

    def sync_all_for_advertiser(self, advertiser_id: str) -> Dict[str, Any]:
        """
        Sync all data (campaigns, ad groups, ads) for an advertiser

        Args:
            advertiser_id: Advertiser ID

        Returns:
            Complete sync result summary
        """
        results = {
            'advertiser_id': advertiser_id,
            'campaigns': {},
            'adgroups': {},
            'ads': {},
            'creatives': {},
            'success': True
        }

        try:
            # Sync campaigns
            results['campaigns'] = self.sync_campaigns(advertiser_id)

            # Sync ad groups
            results['adgroups'] = self.sync_adgroups(advertiser_id)

            # Sync ads
            results['ads'] = self.sync_ads(advertiser_id)

            # Sync creatives
            results['creatives'] = self.sync_creatives(advertiser_id)

            logger.info(f"Complete sync finished for advertiser {advertiser_id}")

        except Exception as e:
            results['success'] = False
            results['error'] = str(e)
            logger.error(f"Complete sync failed for advertiser {advertiser_id}: {e}")

        return results

    def update_advertiser_list_for_token(self) -> Dict[str, Any]:
        """
        Update advertiser list for authorized account

        This method:
        1. Fetches the list of advertiser IDs from TikTok API using /oauth2/advertiser/get/
        2. Updates tt_auth_tokens.advertiser_ids for the current access token
        3. Syncs advertiser information to tt_advertisers table
        4. If token is expired/invalid, marks the token as inactive

        Returns:
            Result summary with updated advertiser count

        Raises:
            Exception: If API call or database update fails
        """
        from ..models.models import AuthToken
        from .tiktok_client import TokenExpiredError

        logger.info("Starting advertiser list update for authorized account")

        try:
            # Fetch advertiser IDs from API
            logger.info("Fetching authorized advertiser list from TikTok API")
            advertiser_ids = self.client.get_authorized_advertisers()

            logger.info(f"Retrieved {len(advertiser_ids)} advertiser IDs from API")

            if not advertiser_ids:
                logger.warning("No advertiser IDs returned from API")
                return {
                    'success': True,
                    'advertiser_count': 0,
                    'updated_count': 0,
                    'message': 'No advertisers found for this account'
                }

            # Update tt_auth_tokens table
            auth_token_record = self.db.query(AuthToken).filter(
                AuthToken.access_token == self.client.access_token
            ).first()

            if auth_token_record:
                logger.info(f"Updating advertiser_ids for token ID {auth_token_record.id}")
                auth_token_record.advertiser_ids = advertiser_ids
                auth_token_record.updated_at = get_current_utc_time()
                self.db.commit()
                logger.info(f"Updated tt_auth_tokens.advertiser_ids with {len(advertiser_ids)} advertisers")
            else:
                logger.warning("No matching auth_token record found for the access_token")

            # Sync advertiser information to tt_advertisers table
            logger.info("Syncing advertiser information to tt_advertisers table")
            synced_count = 0
            failed_count = 0

            # Sync advertiser information using existing method
            for advertiser_id in advertiser_ids:
                try:
                    self.sync_advertiser_info([advertiser_id])
                    synced_count += 1
                except Exception as e:
                    failed_count += 1
                    logger.error(f"Failed to sync advertiser {advertiser_id}: {e}")

            logger.info(
                f"Advertiser list update completed: "
                f"{synced_count} synced, {failed_count} failed"
            )

            return {
                'success': True,
                'advertiser_count': len(advertiser_ids),
                'advertiser_ids': advertiser_ids,
                'synced_count': synced_count,
                'failed_count': failed_count
            }

        except TokenExpiredError as e:
            # Token is expired or invalid, mark it as inactive
            logger.warning(f"Token expired or invalid: {e}")

            auth_token_record = self.db.query(AuthToken).filter(
                AuthToken.access_token == self.client.access_token
            ).first()

            if auth_token_record:
                logger.info(
                    f"Marking token ID {auth_token_record.id} as inactive "
                    f"(user: {auth_token_record.display_name})"
                )
                auth_token_record.is_active = False
                auth_token_record.updated_at = get_current_utc_time()
                self.db.commit()
                logger.info("Token marked as inactive successfully")

            return {
                'success': False,
                'token_expired': True,
                'error': str(e),
                'message': 'Token expired or invalid, marked as inactive'
            }

        except Exception as e:
            self.db.rollback()
            logger.error(f"Advertiser list update failed: {e}")
            raise
