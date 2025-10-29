"""
Slack message fetcher using Slack SDK.
Retrieves messages from public channels within specified date ranges.
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
import time
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError


class SlackFetcher:
    """Fetches messages from Slack channels."""

    def __init__(self, bot_token: str):
        """
        Initialize Slack client.

        Args:
            bot_token: Slack Bot User OAuth Token
        """
        self.client = WebClient(token=bot_token)
        self._validate_token()

    def _validate_token(self):
        """Validate the Slack token by testing authentication."""
        try:
            response = self.client.auth_test()
            print(f"Connected to Slack workspace: {response['team']}")
        except SlackApiError as e:
            raise ValueError(f"Invalid Slack token: {e.response['error']}")

    def get_channels(self) -> List[Dict[str, str]]:
        """
        Get list of public channels the bot has access to.

        Returns:
            List of dicts with 'id' and 'name' keys
        """
        try:
            channels = []
            cursor = None

            while True:
                response = self.client.conversations_list(
                    types="public_channel",
                    exclude_archived=True,
                    limit=100,
                    cursor=cursor
                )

                for channel in response["channels"]:
                    channels.append({
                        "id": channel["id"],
                        "name": channel["name"]
                    })

                cursor = response.get("response_metadata", {}).get("next_cursor")
                if not cursor:
                    break

            return channels

        except SlackApiError as e:
            raise Exception(f"Error fetching channels: {e.response['error']}")

    def fetch_messages(
        self,
        channel_id: str,
        start_ts: float,
        end_ts: float,
        limit: int = 1000
    ) -> List[Dict[str, Any]]:
        """
        Fetch messages from a channel within a time range.

        Args:
            channel_id: Slack channel ID
            start_ts: Start timestamp (Unix epoch)
            end_ts: End timestamp (Unix epoch)
            limit: Maximum number of messages to fetch

        Returns:
            List of message dictionaries with 'user', 'text', 'ts' keys
        """
        try:
            messages = []
            cursor = None
            fetched_count = 0

            while fetched_count < limit:
                # Fetch messages in reverse chronological order
                response = self.client.conversations_history(
                    channel=channel_id,
                    oldest=str(start_ts),
                    latest=str(end_ts),
                    limit=min(200, limit - fetched_count),  # Slack max is 200
                    cursor=cursor
                )

                for msg in response["messages"]:
                    # Filter out bot messages and system messages
                    if msg.get("type") == "message" and "subtype" not in msg:
                        messages.append({
                            "user": msg.get("user", "unknown"),
                            "text": msg.get("text", ""),
                            "ts": msg.get("ts", "")
                        })
                        fetched_count += 1

                # Check if there are more messages
                cursor = response.get("response_metadata", {}).get("next_cursor")
                if not cursor or not response.get("has_more", False):
                    break

                # Rate limiting: Slack allows ~1 request per second
                time.sleep(1)

            # Sort messages chronologically (oldest first)
            messages.sort(key=lambda x: float(x["ts"]))

            return messages

        except SlackApiError as e:
            error_msg = e.response.get("error", "unknown_error")

            if error_msg == "not_in_channel":
                raise Exception(
                    f"Bot is not a member of this channel. "
                    f"Please invite the bot to the channel first."
                )
            else:
                raise Exception(f"Error fetching messages: {error_msg}")

    def get_channel_name(self, channel_id: str) -> str:
        """
        Get channel name from ID.

        Args:
            channel_id: Slack channel ID

        Returns:
            Channel name
        """
        try:
            response = self.client.conversations_info(channel=channel_id)
            return response["channel"]["name"]
        except SlackApiError as e:
            return f"unknown-{channel_id}"

    def get_user_name(self, user_id: str) -> str:
        """
        Get user display name from ID (optional, for enhanced summaries).

        Args:
            user_id: Slack user ID

        Returns:
            User display name or ID if lookup fails
        """
        try:
            response = self.client.users_info(user=user_id)
            user = response["user"]
            return user.get("real_name") or user.get("name") or user_id
        except SlackApiError:
            return user_id

    def post_message(self, channel_id: str, text: str = None, blocks: list = None) -> bool:
        """
        Post a message to a Slack channel.

        Args:
            channel_id: Slack channel ID
            text: Plain text message (fallback)
            blocks: Slack Block Kit formatted message

        Returns:
            True if successful, False otherwise
        """
        try:
            self.client.chat_postMessage(
                channel=channel_id,
                text=text,
                blocks=blocks
            )
            return True
        except SlackApiError as e:
            error_msg = e.response.get("error", "unknown_error")

            if error_msg == "not_in_channel":
                raise Exception(
                    "Bot is not a member of this channel. "
                    "Please invite the bot to the channel first."
                )
            elif error_msg == "missing_scope":
                raise Exception(
                    "Bot lacks 'chat:write' permission. "
                    "Please add this scope in your Slack app settings."
                )
            else:
                raise Exception(f"Error posting message: {error_msg}")

    def format_summary_blocks(self, summary: dict, date_range: str) -> list:
        """
        Format summary as Slack Block Kit blocks.

        Args:
            summary: Summary dictionary
            date_range: Formatted date range string

        Returns:
            List of Slack blocks
        """
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"📊 Summary: #{summary['channel_name']}"
                }
            },
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": f"📅 {date_range}"
                    }
                ]
            },
            {
                "type": "divider"
            }
        ]

        # Add metrics
        tone_emoji = {"positive": "😊", "negative": "😟", "neutral": "😐", "mixed": "🤔"}
        metrics_text = (
            f"*Topics:* {len(summary['topics'])} | "
            f"*Actions:* {len(summary['actions'])} | "
            f"*Tone:* {tone_emoji.get(summary['tone'], '😐')} {summary['tone'].title()}"
        )

        blocks.append({
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": metrics_text
            }
        })

        blocks.append({"type": "divider"})

        # Add summary text (limit to 3000 chars for Slack)
        summary_text = summary['markdown'][:3000]
        if len(summary['markdown']) > 3000:
            summary_text += "\n\n_...truncated for length_"

        blocks.append({
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"*Summary:*\n{summary_text}"
            }
        })

        # Add topics if present
        if summary['topics']:
            topics_text = "• " + "\n• ".join(summary['topics'][:5])
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*🏷️ Top Topics:*\n{topics_text}"
                }
            })

        # Add actions if present
        if summary['actions']:
            actions_list = []
            for action in summary['actions'][:5]:
                if isinstance(action, dict):
                    actions_list.append(f"• {action.get('owner', 'Unknown')}: {action.get('text', '')}")
                else:
                    actions_list.append(f"• {action}")

            actions_text = "\n".join(actions_list)
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*✅ Action Items:*\n{actions_text}"
                }
            })

        # Footer
        blocks.append({
            "type": "context",
            "elements": [
                {
                    "type": "mrkdwn",
                    "text": "🤖 Generated by Slack Summary Streamer"
                }
            ]
        })

        return blocks
