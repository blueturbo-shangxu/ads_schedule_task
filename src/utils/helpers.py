"""Utility functions for data processing"""
from datetime import datetime, timezone
from typing import Optional, Union
import logging

# Get logger without circular import
logger = logging.getLogger('tiktok_ads')


def parse_timestamp(value: Union[str, int, None]) -> Optional[datetime]:
    """
    Parse timestamp from TikTok API response

    TikTok API may return timestamps in different formats:
    - Unix timestamp (integer or string): "1638489522" or 1638489522
    - ISO datetime string: "2025-12-03 02:38:42"

    Args:
        value: Timestamp value from API

    Returns:
        Parsed datetime object or None if value is None/empty
    """
    if not value:
        return None

    try:
        # Try to parse as Unix timestamp (int or string)
        timestamp_int = int(value)
        return datetime.fromtimestamp(timestamp_int, tz=timezone.utc)
    except (ValueError, TypeError):
        pass

    try:
        # Try to parse as datetime string (YYYY-MM-DD HH:MM:SS)
        if isinstance(value, str):
            # Handle various datetime formats
            for fmt in [
                '%Y-%m-%d %H:%M:%S',
                '%Y-%m-%d %H:%M:%S.%f',
                '%Y-%m-%dT%H:%M:%S',
                '%Y-%m-%dT%H:%M:%S.%f',
                '%Y-%m-%dT%H:%M:%SZ',
            ]:
                try:
                    dt = datetime.strptime(value, fmt)
                    # Add UTC timezone if not present
                    if dt.tzinfo is None:
                        dt = dt.replace(tzinfo=timezone.utc)
                    return dt
                except ValueError:
                    continue
    except Exception:
        pass

    # If all parsing attempts fail, log and return None
    logger.warning(f"Failed to parse timestamp: {value}")
    return None


def get_current_utc_time() -> datetime:
    """
    Get current UTC time with timezone info

    Replacement for deprecated datetime.utcnow()

    Returns:
        Current UTC datetime with timezone
    """
    return datetime.now(timezone.utc)
