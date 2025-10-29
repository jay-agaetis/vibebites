"""
Utility functions for date handling and formatting.
"""
from datetime import datetime, timedelta
from typing import Tuple
import time


def get_date_range(range_type: str, custom_start: str = None, custom_end: str = None) -> Tuple[float, float]:
    """
    Get Unix timestamp range based on selection.

    Args:
        range_type: One of 'Today', 'Yesterday', 'Last 7 Days', 'Custom'
        custom_start: Custom start date (YYYY-MM-DD format)
        custom_end: Custom end date (YYYY-MM-DD format)

    Returns:
        Tuple of (start_timestamp, end_timestamp)
    """
    now = datetime.now()

    if range_type == "Today":
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        end = now

    elif range_type == "Yesterday":
        yesterday = now - timedelta(days=1)
        start = yesterday.replace(hour=0, minute=0, second=0, microsecond=0)
        end = yesterday.replace(hour=23, minute=59, second=59, microsecond=999999)

    elif range_type == "Last 7 Days":
        start = (now - timedelta(days=7)).replace(hour=0, minute=0, second=0, microsecond=0)
        end = now

    elif range_type == "Custom":
        if not custom_start or not custom_end:
            raise ValueError("Custom range requires both start and end dates")

        start = datetime.strptime(custom_start, "%Y-%m-%d")
        end = datetime.strptime(custom_end, "%Y-%m-%d").replace(
            hour=23, minute=59, second=59, microsecond=999999
        )

    else:
        raise ValueError(f"Invalid range type: {range_type}")

    # Convert to Unix timestamps
    return start.timestamp(), end.timestamp()


def format_timestamp(ts: float) -> str:
    """
    Format Unix timestamp to readable string.

    Args:
        ts: Unix timestamp

    Returns:
        Formatted date string
    """
    dt = datetime.fromtimestamp(ts)
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def format_date_range(start_ts: float, end_ts: float) -> str:
    """
    Format date range for display.

    Args:
        start_ts: Start timestamp
        end_ts: End timestamp

    Returns:
        Formatted date range string
    """
    start_dt = datetime.fromtimestamp(start_ts)
    end_dt = datetime.fromtimestamp(end_ts)

    start_str = start_dt.strftime("%b %d, %Y")
    end_str = end_dt.strftime("%b %d, %Y")

    if start_str == end_str:
        return start_str
    else:
        return f"{start_str} - {end_str}"


def get_current_timestamp() -> int:
    """Get current Unix timestamp as integer."""
    return int(time.time())


def chunk_list(items: list, chunk_size: int) -> list:
    """
    Split a list into chunks.

    Args:
        items: List to chunk
        chunk_size: Size of each chunk

    Returns:
        List of chunks
    """
    return [items[i:i + chunk_size] for i in range(0, len(items), chunk_size)]
