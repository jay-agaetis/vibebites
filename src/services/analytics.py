"""
Analytics service for summarization metrics and insights.
Provides aggregated data for visualization and trend analysis.
"""
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from collections import Counter
import json


class SummaryAnalytics:
    """Analyze and aggregate summary data for insights."""

    def __init__(self, storage):
        """
        Initialize analytics with storage connection.

        Args:
            storage: SummaryStorage instance
        """
        self.storage = storage

    def get_summary_count(self, days: Optional[int] = None) -> int:
        """
        Get total number of summaries.

        Args:
            days: Limit to last N days (None for all time)

        Returns:
            Count of summaries
        """
        summaries = self.storage.get_all_summaries()

        if days:
            cutoff = datetime.now().timestamp() - (days * 24 * 60 * 60)
            summaries = [s for s in summaries if s['time_end'] >= cutoff]

        return len(summaries)

    def get_tone_distribution(self, days: Optional[int] = None) -> Dict[str, int]:
        """
        Get distribution of conversation tones.

        Args:
            days: Limit to last N days

        Returns:
            Dictionary of tone: count
        """
        summaries = self.storage.get_all_summaries()

        if days:
            cutoff = datetime.now().timestamp() - (days * 24 * 60 * 60)
            summaries = [s for s in summaries if s['time_end'] >= cutoff]

        tones = [s['tone'] for s in summaries if s.get('tone')]
        return dict(Counter(tones))

    def get_tone_trend(self, days: int = 30) -> List[Dict[str, Any]]:
        """
        Get tone trends over time.

        Args:
            days: Number of days to analyze

        Returns:
            List of {date, positive_count, negative_count, neutral_count, mixed_count}
        """
        summaries = self.storage.get_all_summaries()
        cutoff = datetime.now().timestamp() - (days * 24 * 60 * 60)
        recent = [s for s in summaries if s['time_end'] >= cutoff]

        # Group by date
        by_date = {}
        for summary in recent:
            date = datetime.fromtimestamp(summary['time_end']).strftime('%Y-%m-%d')
            if date not in by_date:
                by_date[date] = {'positive': 0, 'negative': 0, 'neutral': 0, 'mixed': 0}

            tone = summary.get('tone', 'neutral')
            by_date[date][tone] = by_date[date].get(tone, 0) + 1

        # Convert to list
        trend = []
        for date in sorted(by_date.keys()):
            trend.append({
                'date': date,
                'positive': by_date[date]['positive'],
                'negative': by_date[date]['negative'],
                'neutral': by_date[date]['neutral'],
                'mixed': by_date[date]['mixed']
            })

        return trend

    def get_top_topics(self, days: Optional[int] = None, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get most common topics across all summaries.

        Args:
            days: Limit to last N days
            limit: Number of top topics to return

        Returns:
            List of {topic, count}
        """
        summaries = self.storage.get_all_summaries()

        if days:
            cutoff = datetime.now().timestamp() - (days * 24 * 60 * 60)
            summaries = [s for s in summaries if s['time_end'] >= cutoff]

        # Collect all topics
        all_topics = []
        for summary in summaries:
            all_topics.extend(summary.get('topics', []))

        # Count and sort
        topic_counts = Counter(all_topics).most_common(limit)

        return [{'topic': topic, 'count': count} for topic, count in topic_counts]

    def get_channel_activity(self, days: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Get activity by channel.

        Args:
            days: Limit to last N days

        Returns:
            List of {channel_name, summary_count, avg_topics, avg_actions}
        """
        summaries = self.storage.get_all_summaries()

        if days:
            cutoff = datetime.now().timestamp() - (days * 24 * 60 * 60)
            summaries = [s for s in summaries if s['time_end'] >= cutoff]

        # Group by channel
        by_channel = {}
        for summary in summaries:
            channel = summary['channel_name']
            if channel not in by_channel:
                by_channel[channel] = {
                    'summaries': [],
                    'total_topics': 0,
                    'total_actions': 0
                }

            by_channel[channel]['summaries'].append(summary)
            by_channel[channel]['total_topics'] += len(summary.get('topics', []))
            by_channel[channel]['total_actions'] += len(summary.get('actions', []))

        # Calculate averages
        activity = []
        for channel, data in by_channel.items():
            count = len(data['summaries'])
            activity.append({
                'channel_name': channel,
                'summary_count': count,
                'avg_topics': round(data['total_topics'] / count, 1) if count > 0 else 0,
                'avg_actions': round(data['total_actions'] / count, 1) if count > 0 else 0
            })

        # Sort by activity
        activity.sort(key=lambda x: x['summary_count'], reverse=True)
        return activity

    def get_action_items_summary(self, days: Optional[int] = None) -> Dict[str, Any]:
        """
        Get summary of action items across all summaries.

        Args:
            days: Limit to last N days

        Returns:
            Dictionary with total_actions, by_owner, etc.
        """
        summaries = self.storage.get_all_summaries()

        if days:
            cutoff = datetime.now().timestamp() - (days * 24 * 60 * 60)
            summaries = [s for s in summaries if s['time_end'] >= cutoff]

        total_actions = 0
        owners = []

        for summary in summaries:
            actions = summary.get('actions', [])
            total_actions += len(actions)

            for action in actions:
                if isinstance(action, dict):
                    owner = action.get('owner', 'Unknown')
                    if owner and owner != 'Unknown':
                        owners.append(owner)

        owner_counts = Counter(owners)

        return {
            'total_actions': total_actions,
            'unique_owners': len(owner_counts),
            'top_owners': [{'owner': o, 'count': c} for o, c in owner_counts.most_common(5)]
        }

    def get_summary_statistics(self, days: Optional[int] = None) -> Dict[str, Any]:
        """
        Get overall summary statistics.

        Args:
            days: Limit to last N days

        Returns:
            Dictionary with various statistics
        """
        summaries = self.storage.get_all_summaries()

        if days:
            cutoff = datetime.now().timestamp() - (days * 24 * 60 * 60)
            summaries = [s for s in summaries if s['time_end'] >= cutoff]

        if not summaries:
            return {
                'total_summaries': 0,
                'unique_channels': 0,
                'total_topics': 0,
                'total_actions': 0,
                'total_questions': 0,
                'avg_topics_per_summary': 0,
                'avg_actions_per_summary': 0,
                'most_active_channel': None
            }

        channels = set(s['channel_name'] for s in summaries)
        total_topics = sum(len(s.get('topics', [])) for s in summaries)
        total_actions = sum(len(s.get('actions', [])) for s in summaries)
        total_questions = sum(len(s.get('open_questions', [])) for s in summaries)

        # Find most active channel
        channel_counts = Counter(s['channel_name'] for s in summaries)
        most_active = channel_counts.most_common(1)[0] if channel_counts else (None, 0)

        return {
            'total_summaries': len(summaries),
            'unique_channels': len(channels),
            'total_topics': total_topics,
            'total_actions': total_actions,
            'total_questions': total_questions,
            'avg_topics_per_summary': round(total_topics / len(summaries), 1),
            'avg_actions_per_summary': round(total_actions / len(summaries), 1),
            'most_active_channel': most_active[0] if most_active[0] else None,
            'most_active_count': most_active[1] if most_active[0] else 0
        }
