"""
Action Executor
Executes recommended actions by posting to Slack.
"""
from typing import Dict, Any
from services.slack_fetcher import SlackFetcher


class ActionExecutor:
    """Executes smart actions by interacting with Slack."""

    def __init__(self, slack_fetcher: SlackFetcher):
        """
        Initialize executor with Slack client.

        Args:
            slack_fetcher: SlackFetcher instance for API calls
        """
        self.slack = slack_fetcher

    def execute_action(
        self,
        action: Dict[str, Any],
        channel_id: str,
        channel_name: str
    ) -> tuple[bool, str]:
        """
        Execute a recommended action.

        Args:
            action: Action dict from ActionRecommender
            channel_id: Slack channel ID
            channel_name: Channel name for display

        Returns:
            Tuple of (success: bool, message: str)
        """
        action_type = action.get('type')

        try:
            if action_type == 'music':
                return self._execute_music_action(action, channel_id, channel_name)

            elif action_type == 'food':
                return self._execute_food_action(action, channel_id, channel_name)

            elif action_type == 'reminder':
                return self._execute_reminder_action(action, channel_id, channel_name)

            elif action_type == 'command':
                return self._execute_command_action(action, channel_id, channel_name)

            else:
                return False, f"Unknown action type: {action_type}"

        except Exception as e:
            return False, f"Error executing action: {str(e)}"

    def _execute_music_action(
        self,
        action: Dict[str, Any],
        channel_id: str,
        channel_name: str
    ) -> tuple[bool, str]:
        """Execute music recommendation action."""
        message = action.get('slack_message', '')

        # Add footer
        message += f"\n\n_💡 Suggestion based on #{channel_name} conversation mood_"

        success = self.slack.post_message(
            channel_id=channel_id,
            text=message
        )

        if success:
            return True, f"🎵 Music suggestion posted to #{channel_name}"
        else:
            return False, "Failed to post music suggestion"

    def _execute_food_action(
        self,
        action: Dict[str, Any],
        channel_id: str,
        channel_name: str
    ) -> tuple[bool, str]:
        """Execute food suggestion action."""
        message = action.get('slack_message', '')

        # Add footer
        message += f"\n\n_🍽️ Suggested for #{channel_name} based on time and team mood_"

        success = self.slack.post_message(
            channel_id=channel_id,
            text=message
        )

        if success:
            return True, f"🍽️ Food suggestion posted to #{channel_name}"
        else:
            return False, "Failed to post food suggestion"

    def _execute_reminder_action(
        self,
        action: Dict[str, Any],
        channel_id: str,
        channel_name: str
    ) -> tuple[bool, str]:
        """Execute reminder action."""
        message = action.get('slack_message', '')

        # Add footer
        message += f"\n\n_Created from #{channel_name} summary_"

        success = self.slack.post_message(
            channel_id=channel_id,
            text=message
        )

        if success:
            owner = action.get('owner', 'team')
            return True, f"⏰ Reminder sent for {owner}"
        else:
            return False, "Failed to post reminder"

    def _execute_command_action(
        self,
        action: Dict[str, Any],
        channel_id: str,
        channel_name: str
    ) -> tuple[bool, str]:
        """Execute Slack command action."""
        message = action.get('slack_message', '')

        # Add footer
        message += f"\n\n_🤖 Auto-detected from #{channel_name} summary_"

        success = self.slack.post_message(
            channel_id=channel_id,
            text=message
        )

        if success:
            action_title = action.get('title', 'Command')
            return True, f"✅ {action_title} posted to #{channel_name}"
        else:
            return False, "Failed to execute command"

    def execute_batch_actions(
        self,
        actions: list[Dict[str, Any]],
        channel_id: str,
        channel_name: str
    ) -> tuple[int, int, list[str]]:
        """
        Execute multiple actions in batch.

        Args:
            actions: List of actions to execute
            channel_id: Slack channel ID
            channel_name: Channel name

        Returns:
            Tuple of (success_count, fail_count, error_messages)
        """
        success_count = 0
        fail_count = 0
        errors = []

        for action in actions:
            success, message = self.execute_action(action, channel_id, channel_name)

            if success:
                success_count += 1
            else:
                fail_count += 1
                errors.append(message)

        return success_count, fail_count, errors
