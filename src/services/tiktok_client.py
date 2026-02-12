"""TikTok Ads API Client"""
import time
import hashlib
import json
import requests
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from urllib.parse import urlencode
from ..utils.config import config
from ..utils.logger import logger


class TokenExpiredError(Exception):
    """Exception raised when access token is expired or invalid"""

    # TikTok API error codes for token issues
    TOKEN_ERROR_CODES = [40001, 40002, 40003, 40100, 40101, 40102, 40103, 40105]

    def __init__(self, message: str, code: int = None):
        self.code = code
        super().__init__(message)


class TikTokAPIClient:
    """TikTok Ads API Client with rate limiting"""

    def __init__(self, access_token: str = None):
        """
        Initialize TikTok API client

        Args:
            access_token: OAuth access token
        """
        self.tiktok_config = config.tiktok
        self.base_url = self.tiktok_config['api']['base_url']
        self.access_token = access_token
        self.qps_limit = self.tiktok_config.get('qps_limit', 1)
        self.request_delay = self.tiktok_config.get('request_delay', 1.5)
        self.last_request_time = 0

    def _rate_limit(self):
        """Implement rate limiting"""
        current_time = time.time()
        time_since_last_request = current_time - self.last_request_time

        if time_since_last_request < self.request_delay:
            sleep_time = self.request_delay - time_since_last_request
            logger.debug(f"Rate limiting: sleeping {sleep_time:.2f}s")
            time.sleep(sleep_time)

        self.last_request_time = time.time()

    def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Dict[str, Any] = None,
        data: Dict[str, Any] = None,
        json_data: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Make HTTP request to TikTok API

        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint
            params: URL parameters
            data: Form data
            json_data: JSON data

        Returns:
            API response data

        Raises:
            Exception: If API request fails
        """
        self._rate_limit()

        url = f"{self.base_url}/{endpoint}"
        headers = {
            "Access-Token": self.access_token
        }

        try:
            logger.info(f"API Request: {method} {endpoint}")
            logger.debug(f"Params: {params}, Data: {data or json_data}")

            response = requests.request(
                method=method,
                url=url,
                headers=headers,
                params=params,
                data=data,
                json=json_data,
                timeout=30
            )

            response.raise_for_status()
            result = response.json()

            # Check TikTok API response
            if result.get('code') != 0:
                error_msg = result.get('message', 'Unknown error')
                logger.error(f"API Error: {result.get('code')} - {error_msg}")
                raise Exception(f"TikTok API Error: {error_msg}")

            logger.info(f"API Success: {endpoint}")
            return result

        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed: {e}")
            raise Exception(f"API request failed: {e}")

    # ========== OAuth Methods ==========

    def get_oauth_url(self, app_id: str, redirect_uri: str, state: str = None) -> str:
        """
        Generate OAuth authorization URL

        Args:
            app_id: TikTok app ID
            redirect_uri: Redirect URI after authorization
            state: State parameter for security

        Returns:
            Authorization URL
        """
        auth_url = self.tiktok_config['api']['auth_url']
        params = {
            'app_id': app_id,
            'redirect_uri': redirect_uri,
            'state': state or 'default_state'
        }
        return f"{auth_url}?{urlencode(params)}"

    def exchange_token(self, auth_code: str) -> Dict[str, Any]:
        """
        Exchange authorization code for access token

        Args:
            auth_code: Authorization code from callback

        Returns:
            Token information including access_token, refresh_token, etc.
        """
        token_url = self.tiktok_config['api']['token_url']

        data = {
            'app_id': self.tiktok_config['app_id'],
            'secret': self.tiktok_config['secret'],
            'auth_code': auth_code
        }

        try:
            response = requests.post(token_url, json=data, timeout=30)
            response.raise_for_status()
            result = response.json()

            if result.get('code') != 0:
                error_msg = result.get('message', 'Unknown error')
                raise Exception(f"Token exchange failed: {error_msg}")

            return result.get('data', {})

        except Exception as e:
            logger.error(f"Token exchange error: {e}")
            raise

    # ========== Advertiser Methods ==========

    def get_advertiser_info(self, advertiser_ids: List[str]) -> List[Dict[str, Any]]:
        """
        Get advertiser information

        Args:
            advertiser_ids: List of advertiser IDs

        Returns:
            List of advertiser information
        """
        endpoint = "advertiser/info/"
        params = {
            'advertiser_ids': json.dumps(advertiser_ids)
        }

        result = self._make_request('GET', endpoint, params=params)
        return result.get('data', {}).get('list', [])

    def get_user_info(self) -> Dict[str, Any]:
        """
        Get current user information

        Returns:
            User information dict with keys:
            - user_id: User ID
            - display_name: User display name
            - email: User email
            - create_time: User creation time
            - avatar_url: User avatar URL
        """
        endpoint = "user/info/"
        result = self._make_request('GET', endpoint)
        return result.get('data', {})

    def get_authorized_advertisers(self) -> List[str]:
        """
        Get list of advertiser IDs authorized for current access token

        This method calls the OAuth2 advertiser API which requires:
        - Access-Token in header
        - secret and app_id as query parameters

        Returns:
            List of advertiser IDs

        Raises:
            TokenExpiredError: If the access token is expired or invalid
        """
        endpoint = "oauth2/advertiser/get/"

        # Add secret and app_id as query parameters per API spec
        params = {
            'secret': self.tiktok_config['secret'],
            'app_id': self.tiktok_config['app_id']
        }

        self._rate_limit()

        url = f"{self.base_url}/{endpoint}"
        headers = {
            "Access-Token": self.access_token
        }

        try:
            logger.info(f"API Request: GET {endpoint}")

            response = requests.get(
                url=url,
                headers=headers,
                params=params,
                timeout=30
            )

            response.raise_for_status()
            result = response.json()

            # Check for token-related errors
            code = result.get('code', 0)
            if code in TokenExpiredError.TOKEN_ERROR_CODES:
                error_msg = result.get('message', 'Token expired or invalid')
                logger.error(f"Token error: {code} - {error_msg}")
                raise TokenExpiredError(error_msg, code)

            # Check other API errors
            if code != 0:
                error_msg = result.get('message', 'Unknown error')
                logger.error(f"API Error: {code} - {error_msg}")
                raise Exception(f"TikTok API Error: {error_msg}")

            logger.info(f"API Success: {endpoint}")

            advertiser_list = result.get('data', {}).get('list', [])

            # Extract advertiser IDs from the list
            advertiser_ids = [
                adv.get('advertiser_id')
                for adv in advertiser_list
                if adv.get('advertiser_id')
            ]

            logger.info(f"Found {len(advertiser_ids)} authorized advertisers")
            return advertiser_ids

        except TokenExpiredError:
            raise
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed: {e}")
            raise Exception(f"API request failed: {e}")

    # ========== Campaign Methods ==========

    def get_campaigns(
        self,
        advertiser_id: str,
        filtering: Dict[str, Any] = None,
        page: int = 1,
        page_size: int = 100
    ) -> Dict[str, Any]:
        """
        Get campaigns for an advertiser

        Args:
            advertiser_id: Advertiser ID
            filtering: Filter conditions
            page: Page number
            page_size: Page size

        Returns:
            Campaign list and pagination info
        """
        endpoint = "campaign/get/"
        params = {
            'advertiser_id': advertiser_id,
            'page': page,
            'page_size': page_size
        }

        if filtering:
            params['filtering'] = filtering

        result = self._make_request('GET', endpoint, params=params)
        return result.get('data', {})

    # ========== Ad Group Methods ==========

    def get_adgroups(
        self,
        advertiser_id: str,
        filtering: Dict[str, Any] = None,
        page: int = 1,
        page_size: int = 100
    ) -> Dict[str, Any]:
        """
        Get ad groups for an advertiser

        Args:
            advertiser_id: Advertiser ID
            filtering: Filter conditions
            page: Page number
            page_size: Page size

        Returns:
            Ad group list and pagination info
        """
        endpoint = "adgroup/get/"
        params = {
            'advertiser_id': advertiser_id,
            'page': page,
            'page_size': page_size
        }

        if filtering:
            params['filtering'] = filtering

        result = self._make_request('GET', endpoint, params=params)
        return result.get('data', {})

    # ========== Ad Methods ==========

    def get_ads(
        self,
        advertiser_id: str,
        filtering: Dict[str, Any] = None,
        page: int = 1,
        page_size: int = 100
    ) -> Dict[str, Any]:
        """
        Get ads for an advertiser

        Args:
            advertiser_id: Advertiser ID
            filtering: Filter conditions
            page: Page number
            page_size: Page size

        Returns:
            Ad list and pagination info
        """
        endpoint = "ad/get/"
        params = {
            'advertiser_id': advertiser_id,
            'page': page,
            'page_size': page_size
        }

        if filtering:
            params['filtering'] = filtering

        result = self._make_request('GET', endpoint, params=params)
        return result.get('data', {})

    # ========== Creative/Asset Methods ==========

    def get_creatives_by_image_ids(
        self,
        advertiser_id: str,
        image_ids: List[str]
    ):
        """
        Get image creatives by image IDs (batch query, max 50 per request)

        Args:
            advertiser_id: Advertiser ID
            image_ids: List of image IDs (will be batched into chunks of 50)

        Yields:
            Image creative data one by one
        """
        if not image_ids:
            return

        batch_size = 50

        # Split into batches of 50
        for i in range(0, len(image_ids), batch_size):
            batch_ids = image_ids[i:i + batch_size]

            endpoint = "file/image/ad/info/"
            params = {
                'advertiser_id': advertiser_id,
                'image_ids': json.dumps(batch_ids)
            }

            try:
                result = self._make_request('GET', endpoint, params=params)
                creatives = result.get('data', {}).get('list', [])
                for creative in creatives:
                    yield creative
            except Exception as e:
                logger.error(f"Error fetching image creatives batch: {e}")
                continue

    def get_video_creatives_by_video_ids(
        self,
        advertiser_id: str,
        video_ids: List[str]
    ):
        """
        Get video creatives by video IDs (batch query, max 50 per request)

        Args:
            advertiser_id: Advertiser ID
            video_ids: List of video IDs (will be batched into chunks of 50)

        Yields:
            Video creative data one by one
        """
        if not video_ids:
            return

        batch_size = 50

        # Split into batches of 50
        for i in range(0, len(video_ids), batch_size):
            batch_ids = video_ids[i:i + batch_size]

            endpoint = "file/video/ad/info/"
            params = {
                'advertiser_id': advertiser_id,
                'video_ids': json.dumps(batch_ids)
            }

            try:
                result = self._make_request('GET', endpoint, params=params)
                creatives = result.get('data', {}).get('list', [])
                for creative in creatives:
                    yield creative
            except Exception as e:
                logger.error(f"Error fetching video creatives batch: {e}")
                continue

    # ========== Reporting Methods ==========

    def get_reports(
        self,
        advertiser_id: str,
        report_type: str,
        data_level: str,
        dimensions: List[str],
        metrics: List[str],
        start_date: str,
        end_date: str,
        filtering: Dict[str, Any] = None,
        page: int = 1,
        page_size: int = 1000
    ) -> Dict[str, Any]:
        """
        Get performance reports

        Args:
            advertiser_id: Advertiser ID
            report_type: Report type (BASIC, AUDIENCE, etc.)
            data_level: Data level (AUCTION_AD, AUCTION_ADGROUP, AUCTION_CAMPAIGN, AUCTION_ADVERTISER)
            dimensions: Dimension list (stat_time_hour, ad_id, etc.)
            metrics: Metric list (impressions, clicks, spend, etc.)
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            filtering: Filter conditions
            page: Page number
            page_size: Page size

        Returns:
            Report data
        """
        endpoint = "report/integrated/get/"

        params = {
            'advertiser_id': advertiser_id,
            'report_type': report_type,
            'data_level': data_level,
            'dimensions': json.dumps(dimensions),
            'metrics': json.dumps(metrics),
            'start_date': start_date,
            'end_date': end_date,
            'page': page,
            'page_size': page_size
        }

        if filtering:
            params['filtering'] = filtering

        result = self._make_request('GET', endpoint, params=params)
        return result.get('data', {})

    def get_hourly_ad_performance(
        self,
        advertiser_id: str,
        start_datetime: str,
        end_datetime: str,
        filtering: Dict[str, Any] = None
    ) -> List[Dict[str, Any]]:
        """
        Get hourly ad performance data

        Args:
            advertiser_id: Advertiser ID
            start_datetime: Start datetime (YYYY-MM-DD HH:00:00)
            end_datetime: End datetime (YYYY-MM-DD HH:00:00)
            filtering: Filter conditions

        Returns:
            Hourly performance data list
        """
        # Convert datetime to date for API
        start_date = start_datetime.split(' ')[0]
        end_date = end_datetime.split(' ')[0]

        # Define metrics to retrieve
        metrics = [
            'spend', 'cpc', 'cpm', 'impressions', 'clicks', 'ctr',
            'conversion', 'cost_per_conversion', 'conversion_rate', 'result',
            'reach', 'frequency', 'cost_per_1000_reached',
            'video_play_actions', 'video_watched_2s', 'video_watched_6s',
            'engaged_view', 'engaged_view_15s',
            'real_time_conversion', 'real_time_cost_per_conversion',
            'real_time_conversion_rate', 'real_time_result',
            'app_install', 'registration', 'purchase', 'complete_payment',
            'total_purchase_value', 'app_event_add_to_cart',
            'checkout', 'view_content'
        ]

        all_data = []
        page = 1
        page_size = 1000

        while True:
            try:
                response = self.get_reports(
                    advertiser_id=advertiser_id,
                    report_type='BASIC',
                    data_level='AUCTION_AD',
                    dimensions=['stat_time_hour', 'ad_id'],
                    metrics=metrics,
                    start_date=start_date,
                    end_date=end_date,
                    filtering=filtering,
                    page=page,
                    page_size=page_size
                )

                records = response.get('list', [])
                if not records:
                    break

                all_data.extend(records)

                # Check if there are more pages
                page_info = response.get('page_info', {})
                total_page = page_info.get('total_page', 1)

                if page >= total_page:
                    break

                page += 1

            except Exception as e:
                logger.error(f"Error fetching hourly performance data: {e}")
                break

        logger.info(f"Retrieved {len(all_data)} hourly performance records")
        return all_data

    # ========== Changelog Methods ==========

    def create_changelog_task(
        self,
        advertiser_id: str,
        start_time: str,
        end_time: str
    ) -> Dict[str, Any]:
        """
        Create changelog download task

        Args:
            advertiser_id: Advertiser ID
            start_time: Start time in format 'YYYY-MM-DD HH:MM:SS'
            end_time: End time in format 'YYYY-MM-DD HH:MM:SS'

        Returns:
            Task creation response with task_id
        """
        endpoint = "changelog/task/create/"

        json_data = {
            'advertiser_id': advertiser_id,
            'start_time': start_time,
            'end_time': end_time
        }

        logger.info(
            f"Creating changelog task for advertiser {advertiser_id} "
            f"from {start_time} to {end_time}"
        )

        result = self._make_request('POST', endpoint, json_data=json_data)
        return result.get('data', {})

    def check_changelog_task(self, advertiser_id: str, task_id: str) -> Dict[str, Any]:
        """
        Check changelog task status

        Args:
            advertiser_id: Advertiser ID
            task_id: Task ID returned from create_changelog_task

        Returns:
            Task status information
        """
        endpoint = "changelog/task/check/"

        params = {
            'advertiser_id': advertiser_id,
            'task_id': task_id
        }

        logger.info(f"Checking changelog task {task_id} for advertiser {advertiser_id}")

        result = self._make_request('GET', endpoint, params=params)
        return result.get('data', {})

    def download_changelog(self, advertiser_id: str, task_id: str) -> Dict[str, Any]:
        """
        Download changelog task result

        Args:
            advertiser_id: Advertiser ID
            task_id: Task ID

        Returns:
            Changelog data with CSV content
        """
        endpoint = "changelog/task/download/"

        params = {
            'advertiser_id': advertiser_id,
            'task_id': task_id
        }

        logger.info(f"Downloading changelog for task {task_id}")

        result = self._make_request('GET', endpoint, params=params)
        data = result.get('data', {})

        # Parse the changelog string (it's returned as a string representation of dict)
        if 'changelog' in data:
            changelog_str = data['changelog']
            # The API returns a string like "{'file_data': b'...', 'file_name': '...'}"
            # We need to parse this carefully
            try:
                import ast
                changelog_dict = ast.literal_eval(changelog_str)
                data['changelog_parsed'] = changelog_dict
            except Exception as e:
                logger.error(f"Failed to parse changelog string: {e}")
                data['changelog_parsed'] = None

        return data
