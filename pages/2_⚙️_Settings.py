"""
Settings Page
Configure API credentials, channel subscriptions, and auto-refresh settings.
"""

import streamlit as st
import sys
import os
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'src'))

from services.slack_fetcher import SlackFetcher
from services.summarizer import SlackSummarizer
from services.storage import SummaryStorage
from services.scheduler import SummaryScheduler
from utils.settings_manager import SettingsManager
from utils.helpers import get_date_range, get_current_timestamp
from utils.styling import inject_custom_css
from utils.auth import AuthManager
from config import Config

# Page configuration
st.set_page_config(
    page_title="Settings - VibeBites",
    page_icon="⚙️",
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

# Initialize storage
storage = SummaryStorage(Config.DATABASE_PATH)

# Load settings from database on first load
if 'settings_loaded' not in st.session_state:
    db_settings = storage.get_user_settings()
    if db_settings:
        SettingsManager.import_settings(db_settings)
    st.session_state.settings_loaded = True

# Header
st.title("⚙️ Settings")
st.markdown("Configure your VibeBites preferences and channel subscriptions")
st.divider()

# ======================
# SECTION 1: API Configuration
# ======================
st.header("🔑 API Configuration")
st.markdown("Configure your API credentials to access Slack and Cohere services.")

col_api1, col_api2 = st.columns(2)

with col_api1:
    default_slack_token = Config.SLACK_BOT_TOKEN or Config.SLACK_ACCESS_TOKEN or st.session_state.get('slack_token', '')
    slack_token = st.text_input(
        "Slack Bot Token",
        value=default_slack_token,
        type="password",
        help="Enter your Slack Bot User OAuth Token (xoxb-...)",
        key="slack_token_input"
    )

with col_api2:
    default_cohere_key = Config.COHERE_API_KEY or st.session_state.get('cohere_key', '')
    cohere_key = st.text_input(
        "Cohere API Key",
        value=default_cohere_key,
        type="password",
        help="Enter your Cohere API key",
        key="cohere_key_input"
    )

# Save API credentials button
if st.button("💾 Save API Credentials", type="primary"):
    SettingsManager.set_api_credentials(slack_token, cohere_key)
    st.success("✅ API credentials saved!")
    st.rerun()

# Validate credentials
is_valid, error_msg = SettingsManager.validate_api_credentials()
if not is_valid:
    st.warning(f"⚠️ {error_msg}")
    st.info("""
    **Required Permissions for Slack Bot:**
    - `channels:history` - Read messages from public channels
    - `channels:read` - View basic channel information
    - `chat:write` - Post summaries back to channels (optional)

    **Get Your Tokens:**
    - [Slack Bot Token](https://api.slack.com/apps)
    - [Cohere API Key](https://dashboard.cohere.com/api-keys)
    """)
    st.stop()

st.success("✅ API credentials are configured")
st.divider()

# ======================
# SECTION 2: Channel Subscriptions
# ======================
st.header("📺 Channel Subscriptions")
st.markdown("Subscribe to channels to automatically track and summarize their conversations.")

# Fetch channels
if st.session_state.channels is None:
    with st.spinner("Loading channels from Slack..."):
        try:
            fetcher = SlackFetcher(slack_token)
            st.session_state.channels = fetcher.get_channels()
        except Exception as e:
            st.error(f"Error fetching channels: {str(e)}")
            st.stop()

# Create channel options
channel_options = {ch["name"]: ch["id"] for ch in st.session_state.channels}
subscribed_channels = SettingsManager.get_subscribed_channels()
currently_subscribed_names = [ch['channel_name'] for ch in subscribed_channels]

# Multi-select for channel subscription
col_ch1, col_ch2 = st.columns([2, 1])

with col_ch1:
    selected_channel_names = st.multiselect(
        "Select channels to subscribe",
        options=list(channel_options.keys()),
        default=currently_subscribed_names,
        help="Choose channels you want to track automatically"
    )

with col_ch2:
    default_date_range = st.selectbox(
        "Default Date Range",
        options=["Yesterday", "Today", "Last 7 Days"],
        help="Default time period for summaries"
    )

# Save subscriptions button
if st.button("💾 Save Channel Subscriptions", type="primary"):
    # Update subscriptions
    new_subscriptions = []
    for ch_name in selected_channel_names:
        ch_id = channel_options[ch_name]
        # Preserve existing date range if already subscribed
        existing = next((ch for ch in subscribed_channels if ch['channel_id'] == ch_id), None)
        date_range = existing['date_range'] if existing else default_date_range

        new_subscriptions.append({
            'channel_id': ch_id,
            'channel_name': ch_name,
            'date_range': date_range
        })

    SettingsManager.set_subscribed_channels(new_subscriptions)

    # Save to database
    settings = SettingsManager.export_settings()
    storage.save_user_settings(settings)

    st.success(f"✅ Subscribed to {len(new_subscriptions)} channel(s)!")
    st.rerun()

# Display current subscriptions
if subscribed_channels:
    st.markdown("### Current Subscriptions")

    # Show subscribed channels in a table-like format
    for idx, ch in enumerate(subscribed_channels):
        col1, col2, col3 = st.columns([2, 1, 1])

        with col1:
            st.markdown(f"**#{ch['channel_name']}**")

        with col2:
            # Allow changing date range per channel
            new_range = st.selectbox(
                "Range",
                options=["Yesterday", "Today", "Last 7 Days"],
                index=["Yesterday", "Today", "Last 7 Days"].index(ch.get('date_range', 'Yesterday')),
                key=f"range_{ch['channel_id']}",
                label_visibility="collapsed"
            )
            if new_range != ch.get('date_range'):
                SettingsManager.update_channel_date_range(ch['channel_id'], new_range)

        with col3:
            if st.button("🗑️ Remove", key=f"remove_{ch['channel_id']}"):
                SettingsManager.unsubscribe_channel(ch['channel_id'])
                settings = SettingsManager.export_settings()
                storage.save_user_settings(settings)
                st.rerun()

else:
    st.info("No channels subscribed yet. Select channels above to get started.")

st.divider()

# ======================
# SECTION 3: Auto-Refresh Settings
# ======================
st.header("⏰ Auto-Refresh Settings")
st.markdown("Automatically refresh summaries for subscribed channels at regular intervals.")

col_refresh1, col_refresh2 = st.columns(2)

with col_refresh1:
    auto_refresh_enabled = st.checkbox(
        "Enable Auto-Refresh",
        value=st.session_state.get('auto_refresh_enabled', False),
        help="Automatically generate summaries at specified intervals"
    )

with col_refresh2:
    refresh_interval = st.selectbox(
        "Refresh Interval",
        options=Config.AVAILABLE_INTERVALS,
        index=Config.AVAILABLE_INTERVALS.index(st.session_state.get('refresh_interval', Config.DEFAULT_REFRESH_INTERVAL)),
        format_func=lambda x: f"{x} hour{'s' if x > 1 else ''}",
        disabled=not auto_refresh_enabled
    )

# Save auto-refresh settings
if st.button("💾 Save Auto-Refresh Settings"):
    SettingsManager.set_auto_refresh_settings(auto_refresh_enabled, refresh_interval)

    # Save to database
    settings = SettingsManager.export_settings()
    storage.save_user_settings(settings)

    st.success("✅ Auto-refresh settings saved!")

    # Setup scheduler if enabled
    if auto_refresh_enabled and subscribed_channels:
        if 'scheduler' not in st.session_state or st.session_state.scheduler is None:
            st.session_state.scheduler = SummaryScheduler()

        st.info(f"⏰ Auto-refresh will run every {refresh_interval} hour{'s' if refresh_interval > 1 else ''} for {len(subscribed_channels)} channel(s)")
    elif not auto_refresh_enabled:
        # Cancel all schedules
        if st.session_state.get('scheduler'):
            st.session_state.scheduler.cancel_all_jobs()
            st.session_state.scheduled_channels.clear()

# Show active scheduled jobs
if st.session_state.get('scheduled_channels'):
    st.caption(f"📅 {len(st.session_state.scheduled_channels)} channel(s) currently scheduled")

    if st.button("❌ Cancel All Schedules"):
        if st.session_state.get('scheduler'):
            st.session_state.scheduler.cancel_all_jobs()
            st.session_state.scheduled_channels.clear()
            st.success("All schedules cancelled")
            st.rerun()

st.divider()

# ======================
# SECTION 4: Generate Summaries Now
# ======================
st.header("🔄 Generate Summaries")
st.markdown("Manually generate summaries for all subscribed channels right now.")

if not subscribed_channels:
    st.warning("No subscribed channels. Subscribe to channels above first.")
else:
    col_gen1, col_gen2 = st.columns([1, 3])

    with col_gen1:
        if st.button("🚀 Generate All Summaries Now", type="primary", use_container_width=True):
            st.session_state.generating_summaries = True
            st.rerun()

    with col_gen2:
        st.caption(f"This will generate summaries for {len(subscribed_channels)} subscribed channel(s)")

    # Generate summaries process
    if st.session_state.get('generating_summaries', False):
        try:
            # Initialize services
            fetcher = SlackFetcher(slack_token)
            summarizer = SlackSummarizer(
                api_key=cohere_key,
                model=Config.COHERE_MODEL,
                temperature=Config.COHERE_TEMPERATURE,
                chunk_size=Config.CHUNK_SIZE,
                chunk_overlap=Config.CHUNK_OVERLAP
            )

            # Progress tracking
            progress_bar = st.progress(0)
            status_text = st.empty()
            results_container = st.container()

            def process_channel(channel_data):
                """Process a single channel."""
                channel_id = channel_data['channel_id']
                channel_name = channel_data['channel_name']
                date_range = channel_data.get('date_range', 'Yesterday')

                try:
                    # Get date range
                    start_ts, end_ts = get_date_range(date_range)

                    # Check for cached summary
                    cached = storage.get_summary(channel_id, int(start_ts), int(end_ts))
                    if cached:
                        return channel_name, cached, "cached"

                    # Fetch messages
                    messages = fetcher.fetch_messages(
                        channel_id=channel_id,
                        start_ts=start_ts,
                        end_ts=end_ts,
                        limit=Config.MAX_MESSAGES_PER_FETCH
                    )

                    if not messages:
                        return channel_name, None, "no_messages"

                    # Generate summary with user name resolution
                    summary_data = summarizer.summarize_messages(
                        messages=messages,
                        channel_name=channel_name,
                        user_resolver=fetcher.get_user_name
                    )

                    # Prepare summary for storage
                    summary_record = {
                        "channel_id": channel_id,
                        "channel_name": channel_name,
                        "time_start": int(start_ts),
                        "time_end": int(end_ts),
                        "last_refresh_ts": get_current_timestamp(),
                        "topics": summary_data.get("topics", []),
                        "actions": summary_data.get("actions", []),
                        "open_questions": summary_data.get("open_questions", []),
                        "tone": summary_data.get("tone", "neutral"),
                        "markdown": summary_data.get("markdown", ""),
                        "last_seen_ts": messages[-1]["ts"] if messages else ""
                    }

                    # Save to database
                    storage.save_summary(summary_record)
                    return channel_name, summary_record, "success"

                except Exception as e:
                    return channel_name, str(e), "error"

            # Process channels in parallel
            completed = 0
            success_count = 0
            error_count = 0

            with ThreadPoolExecutor(max_workers=3) as executor:
                futures = {executor.submit(process_channel, ch): ch for ch in subscribed_channels}

                for future in as_completed(futures):
                    channel_name, result, status = future.result()
                    completed += 1

                    # Update progress
                    progress_bar.progress(completed / len(subscribed_channels))
                    status_text.text(f"Processing: {channel_name} - {status}")

                    # Track results
                    if status == "success":
                        success_count += 1
                        with results_container:
                            st.success(f"✅ #{channel_name} - Summary generated")
                    elif status == "cached":
                        success_count += 1
                        with results_container:
                            st.info(f"📦 #{channel_name} - Using cached summary")
                    elif status == "no_messages":
                        with results_container:
                            st.warning(f"⚠️ #{channel_name} - No messages found")
                    elif status == "error":
                        error_count += 1
                        with results_container:
                            st.error(f"❌ #{channel_name} - Error: {result}")

            # Final summary
            progress_bar.progress(1.0)
            status_text.text("✅ Generation complete!")

            st.success(f"🎉 Generated {success_count} summaries successfully!")
            if error_count > 0:
                st.warning(f"⚠️ {error_count} channel(s) had errors")

            # Clear the generating flag
            st.session_state.generating_summaries = False

            # Offer to go to dashboard
            if st.button("📊 View Dashboard", type="primary"):
                st.switch_page("app.py")

        except Exception as e:
            st.error(f"Error during generation: {str(e)}")
            st.session_state.generating_summaries = False

st.divider()

# ======================
# SECTION 5: Settings Summary & Export
# ======================
st.header("📋 Settings Summary")

col_summary1, col_summary2 = st.columns([2, 1])

with col_summary1:
    st.markdown(SettingsManager.get_settings_summary())

with col_summary2:
    # Export settings
    st.markdown("**Export/Import Settings**")

    settings_json = SettingsManager.export_to_json()
    st.download_button(
        label="📥 Export Settings",
        data=settings_json,
        file_name="vibebites_settings.json",
        mime="application/json",
        use_container_width=True
    )

    # Import settings
    uploaded_file = st.file_uploader("📤 Import Settings", type=['json'])
    if uploaded_file:
        try:
            import_json = uploaded_file.read().decode()
            if SettingsManager.import_from_json(import_json):
                st.success("Settings imported successfully!")
                st.rerun()
            else:
                st.error("Invalid settings file")
        except Exception as e:
            st.error(f"Error importing settings: {str(e)}")

# Footer
st.divider()
st.caption("💡 Settings are automatically saved to the database")
st.caption(f"🕐 Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
