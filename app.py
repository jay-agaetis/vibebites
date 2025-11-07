"""
VibeBites Dashboard - Main Application
Displays summary cards for subscribed channels with click-to-detail functionality.
"""
import streamlit as st
from datetime import datetime
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from services.storage import SummaryStorage
from utils.settings_manager import SettingsManager
from utils.styling import inject_custom_css
from utils.auth import AuthManager
from components import render_summary_cards_grid, render_empty_state, render_loading_skeleton
from config import Config


# Page configuration
st.set_page_config(
    page_title="VibeBites - Slack Summary Dashboard",
    page_icon="🎵",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Apply custom styling
inject_custom_css()

# Initialize authentication
AuthManager.initialize_auth_state()

# Check if user is authenticated
AuthManager.require_auth()

# Initialize session state
SettingsManager.initialize_session_state()

# Initialize storage
storage = SummaryStorage(Config.DATABASE_PATH)


def main():
    """Main dashboard flow."""

    # Header with user info
    col_header1, col_header2 = st.columns([3, 1])

    with col_header1:
        st.title("☕ VibeBites")
        st.caption("Brewing insights from your Slack conversations")

    with col_header2:
        user_info = AuthManager.get_current_user()
        if user_info:
            st.caption(f"👤 {user_info['name']}")
            if st.button("🚪 Logout", use_container_width=True):
                AuthManager.logout()
                st.switch_page("pages/0_🔐_Login.py")

    st.divider()

    # Load settings from database on first visit
    if 'settings_loaded' not in st.session_state:
        db_settings = storage.get_user_settings()
        if db_settings:
            SettingsManager.import_settings(db_settings)
        st.session_state.settings_loaded = True

    # Check if API credentials are configured
    is_valid, error_msg = SettingsManager.validate_api_credentials()

    if not is_valid:
        # Show welcome/setup screen
        show_welcome_screen()
        return

    # Get subscribed channels
    subscribed_channels = SettingsManager.get_subscribed_channels()

    if not subscribed_channels:
        # Show empty state - no channels subscribed
        show_no_subscriptions_screen()
        return

    # Display dashboard header with stats
    display_dashboard_header(subscribed_channels)

    # Load and display summaries
    display_summaries(subscribed_channels)

    # Footer
    st.divider()
    col_footer1, col_footer2, col_footer3 = st.columns(3)

    with col_footer1:
        st.caption(f"📊 Tracking {len(subscribed_channels)} channel(s)")

    with col_footer2:
        auto_refresh = st.session_state.get('auto_refresh_enabled', False)
        refresh_status = "Enabled" if auto_refresh else "Disabled"
        st.caption(f"⏰ Auto-Refresh: {refresh_status}")

    with col_footer3:
        st.caption(f"🕐 {datetime.now().strftime('%b %d, %Y %I:%M %p')}")


def show_welcome_screen():
    """Display welcome screen for first-time users."""
    st.header("Welcome to VibeBites!")
    st.write("Brew actionable insights from your Slack conversations with AI-powered summaries.")

    st.subheader("🚀 Quick Setup Guide")
    st.write("""
    1. Go to **Settings** page
    2. Enter your **Slack Bot Token** and **Cohere API Key**
    3. Subscribe to **Slack channels** you want to track
    4. Generate summaries and return to the dashboard
    """)

    if st.button("⚙️ Go to Settings", type="primary", use_container_width=True):
        st.switch_page("pages/2_⚙️_Settings.py")

    # Info boxes
    st.divider()
    col_info1, col_info2 = st.columns(2)

    with col_info1:
        st.info("""
        **📝 What You'll Need:**
        - Slack Bot Token (xoxb-...)
        - Cohere API Key
        - Access to Slack workspace
        """)

    with col_info2:
        st.info("""
        **🔗 Get Your Tokens:**
        - [Create Slack App](https://api.slack.com/apps)
        - [Get Cohere Key](https://dashboard.cohere.com/api-keys)
        """)


def show_no_subscriptions_screen():
    """Display screen when no channels are subscribed."""
    st.warning("No channels subscribed yet. Time to brew some insights! Subscribe to Slack channels in Settings.")

    if st.button("⚙️ Go to Settings", type="primary", use_container_width=True):
        st.switch_page("pages/2_⚙️_Settings.py")

    st.divider()

    st.markdown("""
    ### 🎯 What Happens Next?

    1. **Subscribe to Channels** - Choose which Slack channels to track
    2. **Set Date Range** - Define the time period for summaries (Yesterday, Today, Last 7 Days)
    3. **Generate Summaries** - Create AI-powered summaries of conversations
    4. **View Dashboard** - See all your summaries in beautiful cards
    5. **Enable Auto-Refresh** - Automatically update summaries at regular intervals
    """)


def display_dashboard_header(subscribed_channels):
    """Display dashboard header with statistics."""
    st.subheader("📊 Dashboard Overview")

    # Get statistics
    total_channels = len(subscribed_channels)
    channel_ids = [ch['channel_id'] for ch in subscribed_channels]

    # Get summaries from database
    summaries = storage.get_subscribed_channel_summaries(channel_ids)
    total_summaries = len(summaries)

    # Calculate total topics and actions
    total_topics = sum(len(s.get('topics', [])) for s in summaries)
    total_actions = sum(len(s.get('actions', [])) for s in summaries)

    # Display metrics
    col_metric1, col_metric2, col_metric3, col_metric4 = st.columns(4)

    with col_metric1:
        st.metric(
            label="📺 Subscribed Channels",
            value=total_channels,
            help="Number of channels you're tracking"
        )

    with col_metric2:
        st.metric(
            label="📝 Active Summaries",
            value=total_summaries,
            help="Number of channels with generated summaries"
        )

    with col_metric3:
        st.metric(
            label="🏷️ Total Topics",
            value=total_topics,
            help="Topics identified across all summaries"
        )

    with col_metric4:
        st.metric(
            label="✅ Action Items",
            value=total_actions,
            help="Action items tracked across all summaries"
        )

    st.divider()


def display_summaries(subscribed_channels):
    """Load and display summary cards."""

    # Get channel IDs
    channel_ids = [ch['channel_id'] for ch in subscribed_channels]

    # Show loading state
    with st.spinner("Loading summaries..."):
        summaries = storage.get_subscribed_channel_summaries(channel_ids)

    # Display header
    col_header1, col_header2 = st.columns([3, 1])

    with col_header1:
        st.subheader("🎯 Channel Summaries")

    with col_header2:
        # Refresh button
        if st.button("🔄 Refresh", use_container_width=True):
            st.rerun()

    # Display summaries
    if summaries:
        render_summary_cards_grid(summaries)
    else:
        # No summaries generated yet
        st.info(f"No summaries generated yet. You've subscribed to {len(subscribed_channels)} channel(s). Time to brew some summaries!")

        if st.button("🚀 Generate Summaries Now", type="primary", use_container_width=True):
            st.switch_page("pages/2_⚙️_Settings.py")

        st.caption("💡 Tip: Go to Settings → Generate Summaries to create your first summaries!")


if __name__ == "__main__":
    main()
