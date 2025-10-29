"""
Settings Manager
Handles user preferences, channel subscriptions, and settings persistence.
"""

import streamlit as st
from typing import Dict, List, Any, Optional
import json


class SettingsManager:
    """Manages user settings and preferences in session state."""

    @staticmethod
    def initialize_session_state():
        """Initialize all required session state variables."""
        defaults = {
            'subscribed_channels': [],  # List of {channel_id, channel_name, date_range}
            'auto_refresh_enabled': False,
            'refresh_interval': 24,  # hours
            'slack_token': '',
            'cohere_key': '',
            'channels': None,  # Cached channel list
            'summary_results': {},
            'scheduler': None,
            'scheduled_channels': set(),
            'selected_summary': None,  # For detail page navigation
            'detail_channel_id': None,
            'detail_time_start': None,
            'detail_time_end': None,
        }

        for key, value in defaults.items():
            if key not in st.session_state:
                st.session_state[key] = value

    @staticmethod
    def get_subscribed_channels() -> List[Dict[str, Any]]:
        """
        Get list of subscribed channels.

        Returns:
            List of channel dictionaries with id, name, and date_range
        """
        return st.session_state.get('subscribed_channels', [])

    @staticmethod
    def set_subscribed_channels(channels: List[Dict[str, Any]]):
        """
        Save subscribed channels to session state.

        Args:
            channels: List of {channel_id, channel_name, date_range}
        """
        st.session_state.subscribed_channels = channels

    @staticmethod
    def subscribe_channel(channel_id: str, channel_name: str, date_range: str = "Yesterday"):
        """
        Subscribe to a single channel.

        Args:
            channel_id: Slack channel ID
            channel_name: Channel display name
            date_range: Default date range for summaries
        """
        subscribed = st.session_state.get('subscribed_channels', [])

        # Check if already subscribed
        if not any(ch['channel_id'] == channel_id for ch in subscribed):
            subscribed.append({
                'channel_id': channel_id,
                'channel_name': channel_name,
                'date_range': date_range
            })
            st.session_state.subscribed_channels = subscribed
            return True
        return False

    @staticmethod
    def unsubscribe_channel(channel_id: str):
        """
        Unsubscribe from a channel.

        Args:
            channel_id: Slack channel ID to unsubscribe from
        """
        subscribed = st.session_state.get('subscribed_channels', [])
        st.session_state.subscribed_channels = [
            ch for ch in subscribed if ch['channel_id'] != channel_id
        ]

    @staticmethod
    def is_subscribed(channel_id: str) -> bool:
        """
        Check if a channel is subscribed.

        Args:
            channel_id: Slack channel ID

        Returns:
            True if subscribed, False otherwise
        """
        subscribed = st.session_state.get('subscribed_channels', [])
        return any(ch['channel_id'] == channel_id for ch in subscribed)

    @staticmethod
    def get_channel_date_range(channel_id: str) -> Optional[str]:
        """
        Get the date range setting for a channel.

        Args:
            channel_id: Slack channel ID

        Returns:
            Date range string or None if not found
        """
        subscribed = st.session_state.get('subscribed_channels', [])
        for ch in subscribed:
            if ch['channel_id'] == channel_id:
                return ch.get('date_range', 'Yesterday')
        return None

    @staticmethod
    def update_channel_date_range(channel_id: str, date_range: str):
        """
        Update the date range for a subscribed channel.

        Args:
            channel_id: Slack channel ID
            date_range: New date range setting
        """
        subscribed = st.session_state.get('subscribed_channels', [])
        for ch in subscribed:
            if ch['channel_id'] == channel_id:
                ch['date_range'] = date_range
                break
        st.session_state.subscribed_channels = subscribed

    @staticmethod
    def get_auto_refresh_settings() -> Dict[str, Any]:
        """
        Get auto-refresh settings.

        Returns:
            Dict with enabled and interval
        """
        return {
            'enabled': st.session_state.get('auto_refresh_enabled', False),
            'interval': st.session_state.get('refresh_interval', 24)
        }

    @staticmethod
    def set_auto_refresh_settings(enabled: bool, interval: int):
        """
        Update auto-refresh settings.

        Args:
            enabled: Whether auto-refresh is enabled
            interval: Refresh interval in hours
        """
        st.session_state.auto_refresh_enabled = enabled
        st.session_state.refresh_interval = interval

    @staticmethod
    def get_api_credentials() -> Dict[str, str]:
        """
        Get API credentials from session state.

        Returns:
            Dict with slack_token and cohere_key
        """
        return {
            'slack_token': st.session_state.get('slack_token', ''),
            'cohere_key': st.session_state.get('cohere_key', '')
        }

    @staticmethod
    def set_api_credentials(slack_token: str, cohere_key: str):
        """
        Save API credentials to session state.

        Args:
            slack_token: Slack bot token
            cohere_key: Cohere API key
        """
        st.session_state.slack_token = slack_token
        st.session_state.cohere_key = cohere_key

    @staticmethod
    def validate_api_credentials() -> tuple[bool, str]:
        """
        Validate that API credentials are configured.

        Returns:
            Tuple of (is_valid, error_message)
        """
        creds = SettingsManager.get_api_credentials()

        if not creds['slack_token']:
            return False, "Slack token is not configured"

        if not creds['cohere_key']:
            return False, "Cohere API key is not configured"

        if not creds['slack_token'].startswith('xoxb-'):
            return False, "Invalid Slack bot token format (should start with 'xoxb-')"

        return True, ""

    @staticmethod
    def export_settings() -> Dict[str, Any]:
        """
        Export all settings to a dictionary.

        Returns:
            Dictionary with all settings
        """
        return {
            'subscribed_channels': st.session_state.get('subscribed_channels', []),
            'auto_refresh_enabled': st.session_state.get('auto_refresh_enabled', False),
            'refresh_interval': st.session_state.get('refresh_interval', 24),
            # Don't export sensitive credentials
        }

    @staticmethod
    def import_settings(settings: Dict[str, Any]):
        """
        Import settings from a dictionary.

        Args:
            settings: Dictionary with settings to import
        """
        if 'subscribed_channels' in settings:
            st.session_state.subscribed_channels = settings['subscribed_channels']

        if 'auto_refresh_enabled' in settings:
            st.session_state.auto_refresh_enabled = settings['auto_refresh_enabled']

        if 'refresh_interval' in settings:
            st.session_state.refresh_interval = settings['refresh_interval']

    @staticmethod
    def export_to_json() -> str:
        """
        Export settings as JSON string.

        Returns:
            JSON string of settings
        """
        return json.dumps(SettingsManager.export_settings(), indent=2)

    @staticmethod
    def import_from_json(json_str: str) -> bool:
        """
        Import settings from JSON string.

        Args:
            json_str: JSON string containing settings

        Returns:
            True if successful, False otherwise
        """
        try:
            settings = json.loads(json_str)
            SettingsManager.import_settings(settings)
            return True
        except json.JSONDecodeError:
            return False

    @staticmethod
    def clear_all_settings():
        """Clear all settings (except API credentials)."""
        st.session_state.subscribed_channels = []
        st.session_state.auto_refresh_enabled = False
        st.session_state.refresh_interval = 24
        st.session_state.summary_results = {}
        st.session_state.scheduled_channels = set()

    @staticmethod
    def get_settings_summary() -> str:
        """
        Get a human-readable summary of current settings.

        Returns:
            Formatted string with settings summary
        """
        subscribed = st.session_state.get('subscribed_channels', [])
        auto_refresh = st.session_state.get('auto_refresh_enabled', False)
        interval = st.session_state.get('refresh_interval', 24)

        summary = f"""
**Settings Summary:**
- Subscribed Channels: {len(subscribed)}
- Auto-Refresh: {'Enabled' if auto_refresh else 'Disabled'}
- Refresh Interval: {interval} hour{'s' if interval > 1 else ''}
        """

        if subscribed:
            summary += "\n\n**Subscribed Channels:**\n"
            for ch in subscribed:
                summary += f"- #{ch['channel_name']} ({ch.get('date_range', 'Yesterday')})\n"

        return summary
