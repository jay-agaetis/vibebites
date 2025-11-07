"""
Analytics Dashboard Page
Visualizes summary metrics, trends, and insights.
"""
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import sys
import os
from datetime import datetime

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'src'))

from services.storage import SummaryStorage
from services.analytics import SummaryAnalytics
from utils.settings_manager import SettingsManager
from utils.styling import inject_custom_css
from utils.auth import AuthManager
from utils.colors import LATTE_SHADES, ESPRESSO_SHADES, MOCHA_SHADES
from config import Config

# Page configuration
st.set_page_config(
    page_title="Analytics - VibeBites",
    page_icon="📊",
    layout="wide"
)

# Apply custom styling
inject_custom_css()

# Initialize authentication
AuthManager.initialize_auth_state()

# Check if user is authenticated
AuthManager.require_auth()

# Initialize session state
SettingsManager.initialize_session_state()

# Initialize services
storage = SummaryStorage(Config.DATABASE_PATH)
analytics = SummaryAnalytics(storage)

# Header
st.title("📊 Analytics Dashboard")
st.markdown("Insights and trends from your Slack summaries")

# Back to Dashboard button
if st.button("← Back to Dashboard"):
    st.switch_page("app.py")

# Time range selector
st.divider()
col_time1, col_time2, col_time3 = st.columns([1, 1, 2])

with col_time1:
    time_range = st.selectbox(
        "Time Range",
        options=["Last 7 Days", "Last 30 Days", "All Time"],
        index=1
    )

# Map selection to days
days_map = {
    "Last 7 Days": 7,
    "Last 30 Days": 30,
    "All Time": None
}
selected_days = days_map[time_range]

# Get statistics
stats = analytics.get_summary_statistics(days=selected_days)

# Check if we have data
if stats['total_summaries'] == 0:
    st.warning("No summary data available yet. Generate some summaries first!")
    st.info("Go to the main page to create channel summaries.")
    st.stop()

# Key Metrics Row
st.divider()
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        label="📝 Total Summaries",
        value=stats['total_summaries'],
        help="Number of summaries generated"
    )

with col2:
    st.metric(
        label="📺 Channels",
        value=stats['unique_channels'],
        help="Unique channels summarized"
    )

with col3:
    st.metric(
        label="🏷️ Topics",
        value=stats['total_topics'],
        delta=f"{stats['avg_topics_per_summary']} avg",
        help="Total topics identified"
    )

with col4:
    st.metric(
        label="✅ Action Items",
        value=stats['total_actions'],
        delta=f"{stats['avg_actions_per_summary']} avg",
        help="Total action items tracked"
    )

# Charts Row 1: Tone Trends and Distribution
st.divider()
st.subheader("💬 Conversation Tone Analysis")

col_chart1, col_chart2 = st.columns(2)

with col_chart1:
    # Tone Trend Over Time
    tone_trend = analytics.get_tone_trend(days=selected_days or 30)

    if tone_trend:
        fig_trend = go.Figure()

        fig_trend.add_trace(go.Scatter(
            x=[t['date'] for t in tone_trend],
            y=[t['positive'] for t in tone_trend],
            name='Positive',
            mode='lines+markers',
            line=dict(color=LATTE_SHADES[600], width=3),
            fill='tonexty'
        ))

        fig_trend.add_trace(go.Scatter(
            x=[t['date'] for t in tone_trend],
            y=[t['neutral'] for t in tone_trend],
            name='Neutral',
            mode='lines+markers',
            line=dict(color=MOCHA_SHADES[500], width=3)
        ))

        fig_trend.add_trace(go.Scatter(
            x=[t['date'] for t in tone_trend],
            y=[t['negative'] for t in tone_trend],
            name='Negative',
            mode='lines+markers',
            line=dict(color=ESPRESSO_SHADES[700], width=3)
        ))

        fig_trend.update_layout(
            title="Tone Trends Over Time",
            xaxis_title="Date",
            yaxis_title="Count",
            hovermode='x unified',
            height=350
        )

        st.plotly_chart(fig_trend, use_container_width=True)
    else:
        st.info("Not enough data for trend analysis")

with col_chart2:
    # Tone Distribution Pie Chart
    tone_dist = analytics.get_tone_distribution(days=selected_days)

    if tone_dist:
        colors = {
            'positive': LATTE_SHADES[600],        # Warm latte for positive
            'neutral': MOCHA_SHADES[500],         # Mocha for neutral
            'negative': ESPRESSO_SHADES[700],     # Dark roast for negative
            'mixed': LATTE_SHADES[400]            # Light latte for mixed
        }

        fig_pie = go.Figure(data=[go.Pie(
            labels=list(tone_dist.keys()),
            values=list(tone_dist.values()),
            marker=dict(colors=[colors.get(t, '#808080') for t in tone_dist.keys()]),
            hole=0.4
        )])

        fig_pie.update_layout(
            title="Tone Distribution",
            height=350,
            showlegend=True
        )

        st.plotly_chart(fig_pie, use_container_width=True)

# Charts Row 2: Topics and Channel Activity
st.divider()
st.subheader("🏷️ Top Topics & Channel Activity")

col_chart3, col_chart4 = st.columns(2)

with col_chart3:
    # Top Topics Bar Chart
    top_topics = analytics.get_top_topics(days=selected_days, limit=10)

    if top_topics:
        fig_topics = go.Figure(data=[
            go.Bar(
                x=[t['count'] for t in top_topics],
                y=[t['topic'] for t in top_topics],
                orientation='h',
                marker=dict(
                    color=[t['count'] for t in top_topics],
                    colorscale='Viridis'
                ),
                text=[t['count'] for t in top_topics],
                textposition='auto'
            )
        ])

        fig_topics.update_layout(
            title="Most Discussed Topics",
            xaxis_title="Mentions",
            yaxis_title="Topic",
            height=400,
            yaxis={'categoryorder': 'total ascending'}
        )

        st.plotly_chart(fig_topics, use_container_width=True)
    else:
        st.info("No topics data available")

with col_chart4:
    # Channel Activity Bar Chart
    channel_activity = analytics.get_channel_activity(days=selected_days)

    if channel_activity:
        fig_channels = go.Figure()

        fig_channels.add_trace(go.Bar(
            x=[c['channel_name'] for c in channel_activity],
            y=[c['summary_count'] for c in channel_activity],
            name='Summaries',
            marker_color=LATTE_SHADES[600]  # Warm latte color
        ))

        fig_channels.update_layout(
            title="Channel Activity",
            xaxis_title="Channel",
            yaxis_title="Summary Count",
            height=400,
            showlegend=False
        )

        st.plotly_chart(fig_channels, use_container_width=True)
    else:
        st.info("No channel activity data available")

# Action Items Summary
st.divider()
st.subheader("✅ Action Items Overview")

action_summary = analytics.get_action_items_summary(days=selected_days)

col_action1, col_action2 = st.columns([1, 2])

with col_action1:
    st.metric("Total Action Items", action_summary['total_actions'])
    st.metric("Unique Owners", action_summary['unique_owners'])

with col_action2:
    if action_summary['top_owners']:
        st.markdown("**Top Contributors:**")
        for owner_data in action_summary['top_owners']:
            st.markdown(f"- **{owner_data['owner']}**: {owner_data['count']} action items")
    else:
        st.info("No action items with owners identified")

# Most Active Channel Highlight
if stats['most_active_channel']:
    st.divider()
    st.success(f"🏆 Most Active Channel: **#{stats['most_active_channel']}** ({stats['most_active_count']} summaries)")

# Footer
st.divider()
st.caption(f"📅 Showing data for: {time_range}")
st.caption(f"🕐 Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
