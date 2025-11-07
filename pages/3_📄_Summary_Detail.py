"""
Summary Detail Page
Displays full summary details with all insights, metrics, and export options.
"""

import streamlit as st
import sys
import os
from datetime import datetime
import json
import csv
import io

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'src'))

from services.slack_fetcher import SlackFetcher
from services.storage import SummaryStorage
from services.summarizer import SlackSummarizer
from services.action_recommender import ActionRecommender
from services.action_executor import ActionExecutor
from utils.helpers import format_date_range
from utils.styling import inject_custom_css
from utils.auth import AuthManager
from config import Config

# Page configuration
st.set_page_config(
    page_title="Summary Detail - VibeBites",
    page_icon="📄",
    layout="wide"
)

# Apply custom styling
inject_custom_css()

# Initialize authentication
AuthManager.initialize_auth_state()

# Check if user is authenticated
AuthManager.require_auth()

# Initialize storage
storage = SummaryStorage(Config.DATABASE_PATH)

# Check if summary data is in session state
if 'selected_summary' not in st.session_state or st.session_state.selected_summary is None:
    st.warning("No summary selected. Redirecting to dashboard...")
    st.info("Please select a summary card from the dashboard to view details.")

    if st.button("📊 Go to Dashboard"):
        st.switch_page("app.py")
    st.stop()

summary = st.session_state.selected_summary

# Back button
col_nav1, col_nav2, col_nav3 = st.columns([1, 2, 1])
with col_nav1:
    if st.button("← Back to Dashboard"):
        st.switch_page("app.py")

# Header
st.title(f"📄 Summary: #{summary['channel_name']}")
st.caption(format_date_range(summary['time_start'], summary['time_end']))
st.divider()

# AI Insights Section
try:
    temp_summarizer = SlackSummarizer(api_key="temp", model="temp")
    insights = temp_summarizer.detect_insights(summary)

    if insights:
        st.subheader("🤖 AI Insights")
        for insight in insights:
            severity_colors = {
                'high': 'error',
                'warning': 'warning',
                'info': 'info',
                'success': 'success'
            }
            message_type = severity_colors.get(insight['severity'], 'info')

            if message_type == 'error':
                st.error(f"{insight['icon']} {insight['message']}")
            elif message_type == 'warning':
                st.warning(f"{insight['icon']} {insight['message']}")
            elif message_type == 'success':
                st.success(f"{insight['icon']} {insight['message']}")
            else:
                st.info(f"{insight['icon']} {insight['message']}")

        st.divider()
except:
    pass  # Skip insights if there's an error

# Metadata cards
st.subheader("📊 Summary Metrics")
col_meta1, col_meta2, col_meta3, col_meta4 = st.columns(4)

with col_meta1:
    st.metric("Topics", len(summary['topics']))

with col_meta2:
    st.metric("Action Items", len(summary['actions']))

with col_meta3:
    st.metric("Open Questions", len(summary['open_questions']))

with col_meta4:
    tone_emoji = {"positive": "😊", "negative": "😟", "neutral": "😐", "mixed": "🤔"}
    st.metric("Tone", f"{tone_emoji.get(summary['tone'], '😐')} {summary['tone'].title()}")

st.divider()

# Summary content - Two column layout
col_content1, col_content2 = st.columns([3, 1])

with col_content1:
    st.subheader("📝 Full Summary")
    st.markdown(summary['markdown'])

with col_content2:
    st.subheader("🏷️ Topics")
    if summary['topics']:
        for topic in summary['topics']:
            st.markdown(f"- {topic}")
    else:
        st.caption("No topics extracted")

    st.divider()

    st.subheader("✅ Action Items")
    if summary['actions']:
        for action in summary['actions']:
            if isinstance(action, dict):
                owner = action.get('owner', 'Unknown')
                text = action.get('text', '')
                st.markdown(f"- **{owner}**: {text}")
            else:
                st.markdown(f"- {action}")
    else:
        st.caption("No actions identified")

    st.divider()

    st.subheader("❓ Open Questions")
    if summary['open_questions']:
        for question in summary['open_questions']:
            st.markdown(f"- {question}")
    else:
        st.caption("No open questions")

# Export and Share section
st.divider()
st.subheader("📤 Export & Share")

col_export1, col_export2, col_export3, col_export4 = st.columns(4)

# Markdown Export
with col_export1:
    st.download_button(
        label="📄 Download Markdown",
        data=summary['markdown'],
        file_name=f"slack_summary_{summary['channel_name']}_{datetime.now().strftime('%Y%m%d')}.md",
        mime="text/markdown",
        key="download_md",
        use_container_width=True
    )

# JSON Export
with col_export2:
    summary_json = json.dumps({
        'channel': summary['channel_name'],
        'date_range': format_date_range(summary['time_start'], summary['time_end']),
        'topics': summary['topics'],
        'actions': summary['actions'],
        'open_questions': summary['open_questions'],
        'tone': summary['tone'],
        'markdown': summary['markdown']
    }, indent=2)

    st.download_button(
        label="📊 Download JSON",
        data=summary_json,
        file_name=f"slack_summary_{summary['channel_name']}_{datetime.now().strftime('%Y%m%d')}.json",
        mime="application/json",
        key="download_json",
        use_container_width=True
    )

# CSV Export
with col_export3:
    csv_buffer = io.StringIO()
    csv_writer = csv.writer(csv_buffer)

    # Header
    csv_writer.writerow(['Type', 'Content'])
    csv_writer.writerow(['Channel', summary['channel_name']])
    csv_writer.writerow(['Date Range', format_date_range(summary['time_start'], summary['time_end'])])
    csv_writer.writerow(['Tone', summary['tone']])
    csv_writer.writerow([])

    # Topics
    csv_writer.writerow(['Topics'])
    for topic in summary['topics']:
        csv_writer.writerow(['', topic])
    csv_writer.writerow([])

    # Actions
    csv_writer.writerow(['Action Items'])
    for action in summary['actions']:
        if isinstance(action, dict):
            csv_writer.writerow(['', f"{action.get('owner', 'Unknown')}: {action.get('text', '')}"])
        else:
            csv_writer.writerow(['', action])
    csv_writer.writerow([])

    # Questions
    csv_writer.writerow(['Open Questions'])
    for question in summary['open_questions']:
        csv_writer.writerow(['', question])

    st.download_button(
        label="📈 Download CSV",
        data=csv_buffer.getvalue(),
        file_name=f"slack_summary_{summary['channel_name']}_{datetime.now().strftime('%Y%m%d')}.csv",
        mime="text/csv",
        key="download_csv",
        use_container_width=True
    )

# Post to Slack
with col_export4:
    if st.button("📤 Post to Slack", key="post_slack", use_container_width=True):
        try:
            # Get Slack token from session state
            slack_token = st.session_state.get('slack_token')
            if not slack_token:
                st.error("Slack token not configured. Go to Settings to configure.")
            else:
                fetcher = SlackFetcher(slack_token)
                date_range_str = format_date_range(summary['time_start'], summary['time_end'])

                # Format and post message
                blocks = fetcher.format_summary_blocks(summary, date_range_str)
                fallback_text = f"Summary for #{summary['channel_name']} ({date_range_str})"

                fetcher.post_message(
                    channel_id=summary['channel_id'],
                    text=fallback_text,
                    blocks=blocks
                )

                st.success(f"✅ Posted to #{summary['channel_name']}!")

        except Exception as e:
            st.error(f"Error posting to Slack: {str(e)}")
            if "chat:write" in str(e):
                st.info("💡 Add 'chat:write' scope to your Slack app in OAuth & Permissions")

# Smart Actions Section
st.divider()
st.subheader("🤖 Smart Actions")
st.caption("AI-powered action recommendations based on this summary")

try:
    # Generate recommendations
    recommender = ActionRecommender()
    recommendations = recommender.analyze_summary(summary)

    if recommendations:
        # Display actions in expandable sections
        for idx, action in enumerate(recommendations):
            with st.expander(f"{action['icon']} {action['title']}", expanded=False):
                st.markdown(f"**{action['description']}**")
                st.write(f"💡 {action['details']}")

                # Show what will be posted
                st.markdown("**Preview of message:**")
                st.code(action['slack_message'], language='text')

                # Execute button
                button_key = f"execute_action_{action['type']}_{idx}"
                if st.button(action['action_text'], key=button_key, type="primary"):
                    # Get Slack token
                    slack_token = st.session_state.get('slack_token')
                    if not slack_token:
                        st.error("Slack token not configured. Go to Settings.")
                    else:
                        try:
                            # Execute action
                            fetcher = SlackFetcher(slack_token)
                            executor = ActionExecutor(fetcher)

                            success, message = executor.execute_action(
                                action,
                                summary['channel_id'],
                                summary['channel_name']
                            )

                            if success:
                                st.success(message)
                            else:
                                st.error(message)

                        except Exception as e:
                            st.error(f"Error: {str(e)}")
    else:
        st.info("No smart actions available for this summary at the moment.")

except Exception as e:
    st.warning(f"Could not generate smart actions: {str(e)}")

# Additional Information
st.divider()
st.subheader("ℹ️ Summary Information")

col_info1, col_info2, col_info3 = st.columns(3)

with col_info1:
    st.markdown(f"**Channel ID:** `{summary['channel_id']}`")
    st.markdown(f"**Last Refresh:** {datetime.fromtimestamp(summary['last_refresh_ts']).strftime('%Y-%m-%d %I:%M %p')}")

with col_info2:
    st.markdown(f"**Time Range:** {format_date_range(summary['time_start'], summary['time_end'])}")
    if summary.get('created_at'):
        st.markdown(f"**Created:** {summary['created_at']}")

with col_info3:
    if summary.get('last_seen_ts'):
        st.markdown(f"**Last Message:** `{summary['last_seen_ts']}`")

# Footer
st.divider()
st.caption("💡 This summary is stored in your local database and can be accessed anytime")
st.caption(f"🕐 Viewed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
