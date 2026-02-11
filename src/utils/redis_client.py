"""Redis client for sync progress tracking"""
import json
import redis
from typing import Dict, Any, Optional, List
from ..utils.config import config
from ..utils.logger import logger


class RedisClient:
    """Redis client wrapper"""

    def __init__(self):
        """Initialize Redis client"""
        self.client = redis.Redis(
            host=config.get('redis.host', 'localhost'),
            port=config.get('redis.port', 6379),
            db=config.get('redis.db', 0),
            password=config.get('redis.password'),
            decode_responses=True,
            socket_connect_timeout=5,
            socket_timeout=5
        )

    def ping(self) -> bool:
        """Test Redis connection"""
        try:
            return self.client.ping()
        except Exception as e:
            logger.error(f"Redis connection failed: {e}")
            return False

    def set(self, key: str, value: Any, ex: int = None) -> bool:
        """
        Set key-value pair

        Args:
            key: Key name
            value: Value (will be JSON serialized if dict/list)
            ex: Expiration time in seconds

        Returns:
            Success status
        """
        try:
            if isinstance(value, (dict, list)):
                value = json.dumps(value)
            return self.client.set(key, value, ex=ex)
        except Exception as e:
            logger.error(f"Redis set error for key {key}: {e}")
            return False

    def get(self, key: str) -> Optional[Any]:
        """
        Get value by key

        Args:
            key: Key name

        Returns:
            Value (JSON parsed if applicable)
        """
        try:
            value = self.client.get(key)
            if value is None:
                return None

            # Try to parse JSON
            try:
                return json.loads(value)
            except (json.JSONDecodeError, TypeError):
                return value
        except Exception as e:
            logger.error(f"Redis get error for key {key}: {e}")
            return None

    def delete(self, key: str) -> bool:
        """Delete key"""
        try:
            return self.client.delete(key) > 0
        except Exception as e:
            logger.error(f"Redis delete error for key {key}: {e}")
            return False

    def exists(self, key: str) -> bool:
        """Check if key exists"""
        try:
            return self.client.exists(key) > 0
        except Exception as e:
            logger.error(f"Redis exists error for key {key}: {e}")
            return False

    def expire(self, key: str, seconds: int) -> bool:
        """Set key expiration"""
        try:
            return self.client.expire(key, seconds)
        except Exception as e:
            logger.error(f"Redis expire error for key {key}: {e}")
            return False

    def hset(self, name: str, key: str, value: Any) -> bool:
        """Set hash field"""
        try:
            if isinstance(value, (dict, list)):
                value = json.dumps(value)
            return self.client.hset(name, key, value)
        except Exception as e:
            logger.error(f"Redis hset error for {name}.{key}: {e}")
            return False

    def hget(self, name: str, key: str) -> Optional[Any]:
        """Get hash field"""
        try:
            value = self.client.hget(name, key)
            if value is None:
                return None

            try:
                return json.loads(value)
            except (json.JSONDecodeError, TypeError):
                return value
        except Exception as e:
            logger.error(f"Redis hget error for {name}.{key}: {e}")
            return None

    def hgetall(self, name: str) -> Dict[str, Any]:
        """Get all hash fields"""
        try:
            data = self.client.hgetall(name)
            result = {}
            for key, value in data.items():
                try:
                    result[key] = json.loads(value)
                except (json.JSONDecodeError, TypeError):
                    result[key] = value
            return result
        except Exception as e:
            logger.error(f"Redis hgetall error for {name}: {e}")
            return {}

    def hdel(self, name: str, *keys: str) -> int:
        """Delete hash fields"""
        try:
            return self.client.hdel(name, *keys)
        except Exception as e:
            logger.error(f"Redis hdel error for {name}: {e}")
            return 0

    def sadd(self, key: str, *values: str) -> int:
        """Add members to set"""
        try:
            return self.client.sadd(key, *values)
        except Exception as e:
            logger.error(f"Redis sadd error for key {key}: {e}")
            return 0

    def smembers(self, key: str) -> set:
        """Get all set members"""
        try:
            return self.client.smembers(key)
        except Exception as e:
            logger.error(f"Redis smembers error for key {key}: {e}")
            return set()

    def srem(self, key: str, *values: str) -> int:
        """Remove members from set"""
        try:
            return self.client.srem(key, *values)
        except Exception as e:
            logger.error(f"Redis srem error for key {key}: {e}")
            return 0


class SyncProgressManager:
    """Sync progress manager using Redis"""

    # Expiration times
    ADVERTISER_SYNC_TTL = 12 * 3600  # 12 hours for advertiser data
    PERFORMANCE_SYNC_TTL = 30 * 60   # 30 minutes for performance data

    # Redis key prefixes
    PREFIX_PROGRESS = "sync:progress"
    PREFIX_ERROR = "sync:error"
    PREFIX_FAILED_ITEMS = "sync:failed"

    def __init__(self, redis_client: RedisClient):
        """Initialize sync progress manager"""
        self.redis = redis_client

    def _get_progress_key(self, sync_type: str, advertiser_id: str) -> str:
        """Get progress key"""
        return f"{self.PREFIX_PROGRESS}:{sync_type}:{advertiser_id}"

    def _get_error_key(self, sync_type: str, advertiser_id: str) -> str:
        """Get error key"""
        return f"{self.PREFIX_ERROR}:{sync_type}:{advertiser_id}"

    def _get_failed_items_key(self, sync_type: str, advertiser_id: str) -> str:
        """Get failed items key"""
        return f"{self.PREFIX_FAILED_ITEMS}:{sync_type}:{advertiser_id}"

    def save_progress(
        self,
        sync_type: str,
        advertiser_id: str,
        progress: Dict[str, Any],
        ttl: int = None
    ) -> bool:
        """
        Save sync progress

        Args:
            sync_type: Sync type (campaigns, adgroups, ads, creatives, performance)
            advertiser_id: Advertiser ID
            progress: Progress data (e.g., {'page': 3, 'total_synced': 150})
            ttl: TTL in seconds (defaults based on sync_type)

        Returns:
            Success status
        """
        if ttl is None:
            ttl = self.PERFORMANCE_SYNC_TTL if sync_type == 'performance' else self.ADVERTISER_SYNC_TTL

        key = self._get_progress_key(sync_type, advertiser_id)
        progress['updated_at'] = str(datetime.now())

        return self.redis.set(key, progress, ex=ttl)

    def get_progress(self, sync_type: str, advertiser_id: str) -> Optional[Dict[str, Any]]:
        """Get sync progress"""
        key = self._get_progress_key(sync_type, advertiser_id)
        return self.redis.get(key)

    def clear_progress(self, sync_type: str, advertiser_id: str) -> bool:
        """Clear sync progress"""
        key = self._get_progress_key(sync_type, advertiser_id)
        return self.redis.delete(key)

    def record_error(
        self,
        sync_type: str,
        advertiser_id: str,
        error: str,
        context: Dict[str, Any] = None
    ) -> bool:
        """Record sync error"""
        key = self._get_error_key(sync_type, advertiser_id)
        error_data = {
            'error': error,
            'context': context or {},
            'timestamp': str(datetime.now())
        }
        return self.redis.set(key, error_data, ex=3600)  # 1 hour

    def get_errors(self, sync_type: str, advertiser_id: str) -> Optional[Dict[str, Any]]:
        """Get sync errors"""
        key = self._get_error_key(sync_type, advertiser_id)
        return self.redis.get(key)

    def add_failed_item(
        self,
        sync_type: str,
        advertiser_id: str,
        item_id: str,
        error: str,
        retry_count: int = 0
    ) -> bool:
        """
        Add failed item to tracking

        Args:
            sync_type: Sync type
            advertiser_id: Advertiser ID
            item_id: Item ID (campaign_id, ad_id, etc.)
            error: Error message
            retry_count: Number of retries attempted

        Returns:
            Success status
        """
        key = self._get_failed_items_key(sync_type, advertiser_id)
        failed_item = {
            'item_id': item_id,
            'error': error,
            'retry_count': retry_count,
            'timestamp': str(datetime.now())
        }
        return self.redis.hset(key, item_id, failed_item)

    def get_failed_items(self, sync_type: str, advertiser_id: str) -> Dict[str, Any]:
        """Get all failed items"""
        key = self._get_failed_items_key(sync_type, advertiser_id)
        return self.redis.hgetall(key)

    def remove_failed_item(self, sync_type: str, advertiser_id: str, item_id: str) -> bool:
        """Remove failed item (after successful retry)"""
        key = self._get_failed_items_key(sync_type, advertiser_id)
        return self.redis.hdel(key, item_id) > 0

    def clear_failed_items(self, sync_type: str, advertiser_id: str) -> bool:
        """Clear all failed items"""
        key = self._get_failed_items_key(sync_type, advertiser_id)
        return self.redis.delete(key)


# Global instances
from datetime import datetime

redis_client = RedisClient()
sync_progress_manager = SyncProgressManager(redis_client)
