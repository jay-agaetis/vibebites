"""
Smart Action Recommender
Analyzes summaries and generates contextual action recommendations.
"""
from typing import Dict, Any, List
from datetime import datetime
import re


class ActionRecommender:
    """Recommends actions based on summary context."""

    # Music recommendations by tone
    MUSIC_SUGGESTIONS = {
        'positive': [
            {'name': 'Upbeat Vibes', 'description': 'High-energy playlist for celebrating wins'},
            {'name': 'Motivation Station', 'description': 'Keep the positive momentum going'},
            {'name': 'Feel Good Hits', 'description': 'Popular uplifting tracks'}
        ],
        'negative': [
            {'name': 'Chill Out', 'description': 'Calming music to reduce stress'},
            {'name': 'Focus & Breathe', 'description': 'Ambient sounds for concentration'},
            {'name': 'Calm & Collected', 'description': 'Relaxing instrumental tracks'}
        ],
        'neutral': [
            {'name': 'Work Beats', 'description': 'Steady rhythm for productivity'},
            {'name': 'Background Jazz', 'description': 'Smooth jazz for focus'},
            {'name': 'Productivity Playlist', 'description': 'Non-distracting work music'}
        ],
        'mixed': [
            {'name': 'Balanced Mix', 'description': 'Variety for different moods'},
            {'name': 'Steady Vibes', 'description': 'Consistent energy throughout'},
            {'name': 'Adaptive Playlist', 'description': 'Music that flows with your day'}
        ]
    }

    # Food suggestions by time of day
    FOOD_SUGGESTIONS = {
        'breakfast': [
            {'name': 'Bagels & Coffee', 'description': 'Classic morning fuel', 'mood_boost': 'positive'},
            {'name': 'Smoothie Bar', 'description': 'Healthy and energizing', 'mood_boost': 'positive'},
            {'name': 'Comfort Breakfast', 'description': 'Warm and cozy start', 'mood_boost': 'negative'}
        ],
        'lunch': [
            {'name': 'Team Lunch Out', 'description': 'Celebrate together at a local spot', 'mood_boost': 'positive'},
            {'name': 'Sandwich & Salad Bar', 'description': 'Quick and healthy options', 'mood_boost': 'neutral'},
            {'name': 'Comfort Food Delivery', 'description': 'Pizza or burgers to lift spirits', 'mood_boost': 'negative'}
        ],
        'dinner': [
            {'name': 'Pizza Party', 'description': 'End the day with a team gathering', 'mood_boost': 'positive'},
            {'name': 'Food Truck Friday', 'description': 'Variety from local vendors', 'mood_boost': 'neutral'},
            {'name': 'Comfort Dinner', 'description': 'Hearty meals to wind down', 'mood_boost': 'negative'}
        ],
        'snack': [
            {'name': 'Energy Boost', 'description': 'Snacks to power through', 'mood_boost': 'neutral'},
            {'name': 'Treat Time', 'description': 'Sweet rewards for the team', 'mood_boost': 'positive'},
            {'name': 'Healthy Snacks', 'description': 'Fruits and nuts', 'mood_boost': 'neutral'}
        ]
    }

    def __init__(self):
        """Initialize the recommender."""
        pass

    def analyze_summary(self, summary: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Analyze a summary and generate action recommendations.

        Args:
            summary: Summary dictionary with tone, topics, actions, etc.

        Returns:
            List of recommended actions with type, description, and data
        """
        recommendations = []

        # Get current time for context
        current_hour = datetime.now().hour

        # 1. Music recommendation based on tone
        music_rec = self.generate_music_recommendation(summary.get('tone', 'neutral'))
        if music_rec:
            recommendations.append(music_rec)

        # 2. Food suggestion based on time and mood
        food_rec = self.generate_food_suggestion(current_hour, summary.get('tone', 'neutral'))
        if food_rec:
            recommendations.append(food_rec)

        # 3. Smart reminders for action items
        reminders = self.generate_reminders(summary.get('actions', []))
        if reminders:
            recommendations.extend(reminders)

        # 4. Slack commands for specific situations
        slack_commands = self.generate_slack_commands(summary)
        if slack_commands:
            recommendations.extend(slack_commands)

        return recommendations

    def generate_music_recommendation(self, tone: str) -> Dict[str, Any]:
        """
        Generate music recommendation based on conversation tone.

        Args:
            tone: Conversation tone (positive, negative, neutral, mixed)

        Returns:
            Music recommendation dict
        """
        suggestions = self.MUSIC_SUGGESTIONS.get(tone, self.MUSIC_SUGGESTIONS['neutral'])
        # Pick the first suggestion
        suggestion = suggestions[0]

        tone_descriptions = {
            'positive': 'Team is energized and positive',
            'negative': 'Team seems stressed or frustrated',
            'neutral': 'Team is focused on work',
            'mixed': 'Team has mixed feelings about topics'
        }

        return {
            'type': 'music',
            'icon': '🎵',
            'title': 'Music Recommendation',
            'description': tone_descriptions.get(tone, 'Based on conversation tone'),
            'suggestion': suggestion['name'],
            'details': suggestion['description'],
            'action_text': f"Suggest '{suggestion['name']}' playlist to team",
            'slack_message': f"🎵 *Music Time!*\n\n{tone_descriptions.get(tone, 'Team vibes detected')} - how about some *{suggestion['name']}*?\n\n_{suggestion['description']}_"
        }

    def generate_food_suggestion(self, hour: int, tone: str) -> Dict[str, Any]:
        """
        Generate food suggestion based on time of day and mood.

        Args:
            hour: Hour of day (0-23)
            tone: Conversation tone

        Returns:
            Food suggestion dict or None
        """
        # Determine meal time
        if 6 <= hour < 10:
            meal_time = 'breakfast'
            time_context = "It's morning - fuel up!"
        elif 11 <= hour < 14:
            meal_time = 'lunch'
            time_context = "Lunchtime approaching!"
        elif 17 <= hour < 20:
            meal_time = 'dinner'
            time_context = "End of day - dinner time?"
        elif 14 <= hour < 17:
            meal_time = 'snack'
            time_context = "Afternoon snack time"
        else:
            return None  # Outside typical meal times

        suggestions = self.FOOD_SUGGESTIONS.get(meal_time, [])

        # Filter by mood boost if available
        matching = [s for s in suggestions if s.get('mood_boost') == tone]
        suggestion = matching[0] if matching else suggestions[0]

        return {
            'type': 'food',
            'icon': '🍽️',
            'title': 'Food Suggestion',
            'description': time_context,
            'suggestion': suggestion['name'],
            'details': suggestion['description'],
            'action_text': f"Suggest {suggestion['name']} to team",
            'slack_message': f"🍽️ *{meal_time.title()} Suggestion*\n\n{time_context}\n\nHow about *{suggestion['name']}*?\n_{suggestion['description']}_"
        }

    def generate_reminders(self, actions: List[Any]) -> List[Dict[str, Any]]:
        """
        Generate smart reminders from action items.

        Args:
            actions: List of action items from summary

        Returns:
            List of reminder recommendations
        """
        if not actions:
            return []

        reminders = []
        urgent_keywords = ['urgent', 'asap', 'immediately', 'critical', 'deadline', 'today']

        for action in actions:
            # Parse action item
            if isinstance(action, dict):
                text = action.get('text', '')
                owner = action.get('owner', 'Unknown')
            else:
                text = str(action)
                owner = 'Unknown'

            # Check for urgency
            is_urgent = any(keyword in text.lower() for keyword in urgent_keywords)

            # Extract timing if mentioned
            timing = self._extract_timing(text)

            # Create reminder
            reminder = {
                'type': 'reminder',
                'icon': '⏰' if is_urgent else '📌',
                'title': 'Smart Reminder' + (' (Urgent!)' if is_urgent else ''),
                'description': f"Remind {owner}",
                'suggestion': text,
                'details': f"Create Slack reminder for {owner}",
                'action_text': f"Send reminder to {owner}",
                'slack_message': self._format_reminder_message(owner, text, timing, is_urgent),
                'is_urgent': is_urgent,
                'owner': owner,
                'timing': timing
            }

            reminders.append(reminder)

            # Limit to top 5 reminders
            if len(reminders) >= 5:
                break

        return reminders

    def generate_slack_commands(self, summary: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Generate Slack command recommendations based on summary content.

        Args:
            summary: Summary dictionary

        Returns:
            List of command recommendations
        """
        commands = []
        markdown = summary.get('markdown', '')
        tone = summary.get('tone', 'neutral')
        open_questions = summary.get('open_questions', [])

        # Check for blockers
        blocker_keywords = ['blocked', 'blocker', 'stuck', 'waiting for', 'can\'t proceed']
        has_blocker = any(keyword in markdown.lower() for keyword in blocker_keywords)

        if has_blocker:
            commands.append({
                'type': 'command',
                'icon': '⚠️',
                'title': 'Alert: Blocker Detected',
                'description': 'Team mentioned being blocked',
                'suggestion': 'Post blocker alert',
                'details': 'Notify relevant stakeholders',
                'action_text': 'Send blocker alert',
                'slack_message': f"⚠️ *Blocker Alert*\n\nThe team in #{summary.get('channel_name', 'this channel')} mentioned being blocked on something.\n\n_Check the latest messages for details._"
            })

        # Many open questions
        if len(open_questions) >= 3:
            commands.append({
                'type': 'command',
                'icon': '❓',
                'title': 'Discussion Needed',
                'description': f"{len(open_questions)} unanswered questions",
                'suggestion': 'Schedule discussion thread',
                'details': 'Create thread to address open questions',
                'action_text': 'Start discussion',
                'slack_message': f"❓ *Open Questions Discussion*\n\nWe have {len(open_questions)} open questions that need addressing:\n\n" + "\n".join([f"• {q}" for q in open_questions[:3]]) + "\n\n_Let's discuss! 🧵_"
            })

        # Positive tone - share wins
        if tone == 'positive':
            commands.append({
                'type': 'command',
                'icon': '🎉',
                'title': 'Celebrate Wins',
                'description': 'Great energy in this conversation!',
                'suggestion': 'Share positive updates',
                'details': 'Post celebration message',
                'action_text': 'Celebrate with team',
                'slack_message': f"🎉 *Team Wins!*\n\nGreat energy in #{summary.get('channel_name', 'the team')}! Keep up the awesome work!\n\n_Check the latest summary for highlights._"
            })

        return commands

    def _extract_timing(self, text: str) -> str:
        """Extract timing information from action text."""
        timing_patterns = {
            'today': r'\btoday\b',
            'tomorrow': r'\btomorrow\b',
            'this week': r'\bthis week\b',
            'next week': r'\bnext week\b',
            'asap': r'\basap\b',
            'urgent': r'\burgent\b'
        }

        for timing, pattern in timing_patterns.items():
            if re.search(pattern, text.lower()):
                return timing

        return 'soon'

    def _format_reminder_message(self, owner: str, text: str, timing: str, is_urgent: bool) -> str:
        """Format a reminder message for Slack."""
        urgency = "🔴 *URGENT* " if is_urgent else ""
        timing_text = f"⏰ Due: {timing.title()}\n" if timing and timing != 'soon' else ""

        return f"{urgency}📌 *Reminder*\n\n{timing_text}@{owner}: {text}\n\n_This reminder was auto-generated from the channel summary._"
