"""
SQLite storage layer for Slack summaries.
Handles database initialization and CRUD operations.
"""
import sqlite3
import json
from datetime import datetime
from typing import Optional, List, Dict, Any
from pathlib import Path
import os


class SummaryStorage:
    """Manages SQLite storage for Slack channel summaries."""

    def __init__(self, db_path: str):
        """Initialize storage with database path."""
        self.db_path = db_path

        # Ensure data directory exists
        os.makedirs(os.path.dirname(db_path), exist_ok=True)

        # Initialize database
        self._init_db()

    def _init_db(self):
        """Create tables if they don't exist."""
        with sqlite3.connect(self.db_path) as conn:
            # Summaries table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS summaries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    channel_id TEXT NOT NULL,
                    channel_name TEXT NOT NULL,
                    time_start INTEGER NOT NULL,
                    time_end INTEGER NOT NULL,
                    last_refresh_ts INTEGER NOT NULL,
                    topics TEXT,
                    actions TEXT,
                    open_questions TEXT,
                    tone TEXT,
                    markdown TEXT,
                    last_seen_ts TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(channel_id, time_start, time_end)
                )
            """)

            # User settings table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS user_settings (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    subscribed_channels TEXT,
                    auto_refresh_enabled INTEGER DEFAULT 0,
                    refresh_interval INTEGER DEFAULT 24,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            conn.commit()

    def save_summary(self, summary: Dict[str, Any]) -> int:
        """
        Save or update a summary.

        Args:
            summary: Dictionary containing summary data matching PRD schema

        Returns:
            ID of the saved summary
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                INSERT INTO summaries
                (channel_id, channel_name, time_start, time_end, last_refresh_ts,
                 topics, actions, open_questions, tone, markdown, last_seen_ts)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(channel_id, time_start, time_end)
                DO UPDATE SET
                    last_refresh_ts = excluded.last_refresh_ts,
                    topics = excluded.topics,
                    actions = excluded.actions,
                    open_questions = excluded.open_questions,
                    tone = excluded.tone,
                    markdown = excluded.markdown,
                    last_seen_ts = excluded.last_seen_ts
            """, (
                summary["channel_id"],
                summary["channel_name"],
                summary["time_start"],
                summary["time_end"],
                summary["last_refresh_ts"],
                json.dumps(summary.get("topics", [])),
                json.dumps(summary.get("actions", [])),
                json.dumps(summary.get("open_questions", [])),
                summary.get("tone", ""),
                summary.get("markdown", ""),
                summary.get("last_seen_ts", "")
            ))
            conn.commit()
            return cursor.lastrowid

    def get_summary(
        self,
        channel_id: str,
        time_start: int,
        time_end: int
    ) -> Optional[Dict[str, Any]]:
        """
        Retrieve a specific summary.

        Args:
            channel_id: Slack channel ID
            time_start: Start timestamp
            time_end: End timestamp

        Returns:
            Summary dictionary or None if not found
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT * FROM summaries
                WHERE channel_id = ? AND time_start = ? AND time_end = ?
            """, (channel_id, time_start, time_end))

            row = cursor.fetchone()
            if row:
                return self._row_to_dict(row)
            return None

    def get_latest_summary(self, channel_id: str) -> Optional[Dict[str, Any]]:
        """
        Get the most recent summary for a channel.

        Args:
            channel_id: Slack channel ID

        Returns:
            Latest summary or None
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT * FROM summaries
                WHERE channel_id = ?
                ORDER BY time_end DESC
                LIMIT 1
            """, (channel_id,))

            row = cursor.fetchone()
            if row:
                return self._row_to_dict(row)
            return None

    def get_all_summaries(self, channel_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get all summaries, optionally filtered by channel.

        Args:
            channel_id: Optional channel ID filter

        Returns:
            List of summary dictionaries
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row

            if channel_id:
                cursor = conn.execute("""
                    SELECT * FROM summaries
                    WHERE channel_id = ?
                    ORDER BY time_end DESC
                """, (channel_id,))
            else:
                cursor = conn.execute("""
                    SELECT * FROM summaries
                    ORDER BY time_end DESC
                """)

            return [self._row_to_dict(row) for row in cursor.fetchall()]

    def _row_to_dict(self, row: sqlite3.Row) -> Dict[str, Any]:
        """Convert database row to dictionary with JSON parsing."""
        return {
            "id": row["id"],
            "channel_id": row["channel_id"],
            "channel_name": row["channel_name"],
            "time_start": row["time_start"],
            "time_end": row["time_end"],
            "last_refresh_ts": row["last_refresh_ts"],
            "topics": json.loads(row["topics"]) if row["topics"] else [],
            "actions": json.loads(row["actions"]) if row["actions"] else [],
            "open_questions": json.loads(row["open_questions"]) if row["open_questions"] else [],
            "tone": row["tone"],
            "markdown": row["markdown"],
            "last_seen_ts": row["last_seen_ts"],
            "created_at": row["created_at"]
        }

    def save_user_settings(self, settings: Dict[str, Any]) -> bool:
        """
        Save user settings to database.

        Args:
            settings: Dictionary with subscribed_channels, auto_refresh_enabled, refresh_interval

        Returns:
            True if successful
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO user_settings (id, subscribed_channels, auto_refresh_enabled, refresh_interval, updated_at)
                VALUES (1, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(id) DO UPDATE SET
                    subscribed_channels = excluded.subscribed_channels,
                    auto_refresh_enabled = excluded.auto_refresh_enabled,
                    refresh_interval = excluded.refresh_interval,
                    updated_at = CURRENT_TIMESTAMP
            """, (
                json.dumps(settings.get('subscribed_channels', [])),
                1 if settings.get('auto_refresh_enabled', False) else 0,
                settings.get('refresh_interval', 24)
            ))
            conn.commit()
            return True

    def get_user_settings(self) -> Optional[Dict[str, Any]]:
        """
        Get user settings from database.

        Returns:
            Settings dictionary or None if not found
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("SELECT * FROM user_settings WHERE id = 1")
            row = cursor.fetchone()

            if row:
                return {
                    'subscribed_channels': json.loads(row['subscribed_channels']) if row['subscribed_channels'] else [],
                    'auto_refresh_enabled': bool(row['auto_refresh_enabled']),
                    'refresh_interval': row['refresh_interval'],
                    'created_at': row['created_at'],
                    'updated_at': row['updated_at']
                }
            return None

    def get_subscribed_channel_summaries(self, channel_ids: List[str] = None) -> List[Dict[str, Any]]:
        """
        Get the latest summary for each subscribed channel.

        Args:
            channel_ids: Optional list of channel IDs to filter by

        Returns:
            List of latest summaries for subscribed channels
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row

            if channel_ids:
                # Get latest summary for each specified channel
                placeholders = ','.join('?' * len(channel_ids))
                query = f"""
                    SELECT s1.*
                    FROM summaries s1
                    INNER JOIN (
                        SELECT channel_id, MAX(time_end) as max_time
                        FROM summaries
                        WHERE channel_id IN ({placeholders})
                        GROUP BY channel_id
                    ) s2 ON s1.channel_id = s2.channel_id AND s1.time_end = s2.max_time
                    ORDER BY s1.time_end DESC
                """
                cursor = conn.execute(query, channel_ids)
            else:
                # Get latest summary for all channels
                cursor = conn.execute("""
                    SELECT s1.*
                    FROM summaries s1
                    INNER JOIN (
                        SELECT channel_id, MAX(time_end) as max_time
                        FROM summaries
                        GROUP BY channel_id
                    ) s2 ON s1.channel_id = s2.channel_id AND s1.time_end = s2.max_time
                    ORDER BY s1.time_end DESC
                """)

            return [self._row_to_dict(row) for row in cursor.fetchall()]

    def delete_channel_summaries(self, channel_id: str) -> int:
        """
        Delete all summaries for a channel.

        Args:
            channel_id: Channel ID to delete summaries for

        Returns:
            Number of deleted summaries
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("DELETE FROM summaries WHERE channel_id = ?", (channel_id,))
            conn.commit()
            return cursor.rowcount
