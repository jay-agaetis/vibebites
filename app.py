"""
Slack Summary Streamer - Main Streamlit Application
Fetches and summarizes Slack channel conversations using Cohere AI.
"""
import streamlit as st
from datetime import datetime, date
import sys
import os
from concurrent.futures import ThreadPoolExecutor, as_completed

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from services.slack_fetcher import SlackFetcher
from services.summarizer import SlackSummarizer
from services.storage import SummaryStorage
from services.scheduler import SummaryScheduler
from utils.helpers import get_date_range, format_date_range, get_current_timestamp
from config import Config


# Page configuration
st.set_page_config(
    page_title="Slack Summary Streamer",
    page_icon="💬",
    layout="wide"
)

# Initialize session state
if 'channels' not in st.session_state:
    st.session_state.channels = None
if 'summary_results' not in st.session_state:
    st.session_state.summary_results = {}  # Changed to dict to store multiple summaries
if 'scheduler' not in st.session_state:
    st.session_state.scheduler = SummaryScheduler()
if 'scheduled_channels' not in st.session_state:
    st.session_state.scheduled_channels = set()  # Track which channels have auto-refresh enabled


def main():
    """Main application flow."""
    st.title("💬 Slack Summary Streamer")
    st.markdown("Generate AI-powered summaries of Slack channel conversations")

    # Sidebar for configuration
    with st.sidebar:
        st.header("⚙️ Configuration")

        # API Token input - prioritize bot token
        default_token = Config.SLACK_BOT_TOKEN or Config.SLACK_ACCESS_TOKEN or ""
        slack_token = st.text_input(
            "Slack Bot Token",
            value=default_token,
            type="password",
            help="Enter your Slack Bot User OAuth Token (xoxb-...)"
        )

        cohere_key = st.text_input(
            "Cohere API Key",
            value=Config.COHERE_API_KEY or "",
            type="password",
            help="Enter your Cohere API key"
        )

        st.divider()

        # Auto-refresh settings
        st.header("⏰ Auto-Refresh")

        enable_auto_refresh = st.checkbox(
            "Enable Auto-Refresh",
            help="Automatically refresh summaries at specified intervals"
        )

        refresh_interval = st.selectbox(
            "Refresh Interval",
            options=Config.AVAILABLE_INTERVALS,
            index=Config.AVAILABLE_INTERVALS.index(Config.DEFAULT_REFRESH_INTERVAL),
            format_func=lambda x: f"{x} hour{'s' if x > 1 else ''}",
            disabled=not enable_auto_refresh
        )

        # Show active scheduled jobs
        if st.session_state.scheduled_channels:
            st.caption(f"📅 {len(st.session_state.scheduled_channels)} channel(s) scheduled")

            if st.button("Cancel All Schedules"):
                st.session_state.scheduler.cancel_all_jobs()
                st.session_state.scheduled_channels.clear()
                st.rerun()

        st.divider()
        st.caption("Need tokens?")
        st.caption("[Get Slack Token](https://api.slack.com/apps)")
        st.caption("[Get Cohere Key](https://dashboard.cohere.com/api-keys)")

    # Check if tokens are configured
    if not slack_token or not cohere_key:
        st.warning("Please configure your API tokens in the sidebar to continue.")
        st.info("""
        **Required Permissions for Slack Bot:**
        - `channels:history` - Read messages from public channels
        - `channels:read` - View basic channel information
        """)
        return

    # Store tokens in session state for use in callbacks
    st.session_state.slack_token = slack_token
    st.session_state.cohere_key = cohere_key

    # Initialize services
    try:
        fetcher = SlackFetcher(slack_token)
        summarizer = SlackSummarizer(
            api_key=cohere_key,
            model=Config.COHERE_MODEL,
            temperature=Config.COHERE_TEMPERATURE,
            chunk_size=Config.CHUNK_SIZE,
            chunk_overlap=Config.CHUNK_OVERLAP
        )
        storage = SummaryStorage(Config.DATABASE_PATH)

    except Exception as e:
        st.error(f"Error initializing services: {str(e)}")
        return

    # Main interface
    col1, col2 = st.columns([2, 1])

    with col1:
        st.subheader("📺 Channel Selection")

        # Fetch channels
        if st.session_state.channels is None:
            with st.spinner("Loading channels..."):
                try:
                    st.session_state.channels = fetcher.get_channels()
                except Exception as e:
                    st.error(f"Error fetching channels: {str(e)}")
                    return

        # Channel selector - now supports multiple
        channel_options = {ch["name"]: ch["id"] for ch in st.session_state.channels}
        selected_channel_names = st.multiselect(
            "Select channels",
            options=list(channel_options.keys()),
            help="Choose one or more public channels to summarize"
        )

    with col2:
        st.subheader("📅 Date Range")

        range_type = st.selectbox(
            "Time Period",
            options=["Yesterday", "Today", "Last 7 Days", "Custom"],
            help="Select the time range for messages"
        )

        # Custom date inputs
        if range_type == "Custom":
            custom_start = st.date_input("Start Date", value=date.today())
            custom_end = st.date_input("End Date", value=date.today())
        else:
            custom_start = None
            custom_end = None

    # Generate summary button
    st.divider()

    col_btn1, col_btn2, col_btn3 = st.columns([1, 1, 2])

    with col_btn1:
        generate_btn = st.button("🔄 Generate Summary", type="primary", use_container_width=True)

    with col_btn2:
        if st.session_state.summary_results:
            clear_btn = st.button("🗑️ Clear All", use_container_width=True)
            if clear_btn:
                st.session_state.summary_results = {}
                st.rerun()

    # Generate summary
    if generate_btn:
        if not selected_channel_names:
            st.warning("Please select at least one channel")
            return

        try:
            # Get date range
            if range_type == "Custom":
                start_ts, end_ts = get_date_range(
                    range_type,
                    custom_start=custom_start.strftime("%Y-%m-%d"),
                    custom_end=custom_end.strftime("%Y-%m-%d")
                )
            else:
                start_ts, end_ts = get_date_range(range_type)

            # Process multiple channels
            st.session_state.summary_results = {}

            # Create progress container
            progress_container = st.container()
            with progress_container:
                st.info(f"Processing {len(selected_channel_names)} channel(s)...")
                progress_bar = st.progress(0)
                status_text = st.empty()

            def process_channel(channel_name):
                """Process a single channel."""
                channel_id = channel_options[channel_name]

                try:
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

                    # Generate summary
                    summary_data = summarizer.summarize_messages(
                        messages=messages,
                        channel_name=channel_name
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
            with ThreadPoolExecutor(max_workers=3) as executor:
                futures = {executor.submit(process_channel, ch_name): ch_name
                          for ch_name in selected_channel_names}

                for future in as_completed(futures):
                    channel_name, result, status = future.result()
                    completed += 1

                    # Update progress
                    progress_bar.progress(completed / len(selected_channel_names))
                    status_text.text(f"Processed: {channel_name} - {status}")

                    if status == "success" or status == "cached":
                        st.session_state.summary_results[channel_name] = result
                    elif status == "no_messages":
                        st.warning(f"No messages found in #{channel_name}")
                    elif status == "error":
                        st.error(f"Error processing #{channel_name}: {result}")

            # Clear progress indicators
            progress_container.empty()

            if st.session_state.summary_results:
                st.success(f"✅ Generated {len(st.session_state.summary_results)} summaries!")

                # Setup auto-refresh if enabled
                if enable_auto_refresh:
                    def background_refresh(channel_id, channel_name, date_range_type):
                        """Background task to refresh summary."""
                        try:
                            start_ts, end_ts = get_date_range(date_range_type)
                            messages = fetcher.fetch_messages(channel_id, start_ts, end_ts, Config.MAX_MESSAGES_PER_FETCH)

                            if messages:
                                summary_data = summarizer.summarize_messages(messages, channel_name)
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
                                storage.save_summary(summary_record)
                        except Exception as e:
                            print(f"Error in background refresh for {channel_name}: {e}")

                    for channel_name in st.session_state.summary_results.keys():
                        channel_id = channel_options[channel_name]
                        job_id = f"refresh_{channel_id}"

                        st.session_state.scheduler.schedule_channel_summary(
                            job_id=job_id,
                            callback=background_refresh,
                            interval_hours=refresh_interval,
                            channel_id=channel_id,
                            channel_name=channel_name,
                            date_range_type=range_type
                        )
                        st.session_state.scheduled_channels.add(channel_name)

                    st.info(f"⏰ Auto-refresh enabled: Every {refresh_interval} hour{'s' if refresh_interval > 1 else ''}")
            else:
                st.warning("No summaries were generated")

        except Exception as e:
            st.error(f"Error generating summaries: {str(e)}")
            return

    # Display summaries
    if st.session_state.summary_results:
        st.divider()
        st.header("📊 Channel Summaries")

        # Use tabs if multiple channels, otherwise direct display
        if len(st.session_state.summary_results) == 1:
            # Single channel - direct display
            channel_name = list(st.session_state.summary_results.keys())[0]
            summary = st.session_state.summary_results[channel_name]
            display_summary(summary)
        else:
            # Multiple channels - use tabs
            tabs = st.tabs([f"#{ch_name}" for ch_name in st.session_state.summary_results.keys()])

            for tab, (channel_name, summary) in zip(tabs, st.session_state.summary_results.items()):
                with tab:
                    display_summary(summary)


def display_summary(summary):
    """Display a single channel summary."""
    # Header
    st.subheader(f"#{summary['channel_name']}")
    st.caption(format_date_range(summary['time_start'], summary['time_end']))

    # Metadata cards
    col_meta1, col_meta2, col_meta3 = st.columns(3)

    with col_meta1:
        st.metric("Topics", len(summary['topics']))

    with col_meta2:
        st.metric("Action Items", len(summary['actions']))

    with col_meta3:
        tone_emoji = {"positive": "😊", "negative": "😟", "neutral": "😐", "mixed": "🤔"}
        st.metric("Tone", f"{tone_emoji.get(summary['tone'], '😐')} {summary['tone'].title()}")

    st.divider()

    # Summary content
    col_content1, col_content2 = st.columns([3, 1])

    with col_content1:
        st.subheader("📝 Summary")
        st.markdown(summary['markdown'])

    with col_content2:
        st.subheader("🏷️ Topics")
        if summary['topics']:
            for topic in summary['topics']:
                st.markdown(f"- {topic}")
        else:
            st.caption("No topics extracted")

        st.subheader("✅ Actions")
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

        st.subheader("❓ Open Questions")
        if summary['open_questions']:
            for question in summary['open_questions']:
                st.markdown(f"- {question}")
        else:
            st.caption("No open questions")

    # Export and Share section
    st.divider()
    col_export1, col_export2, col_export3 = st.columns([2, 1, 1])

    with col_export2:
        st.download_button(
            label="📥 Download Markdown",
            data=summary['markdown'],
            file_name=f"slack_summary_{summary['channel_name']}_{datetime.now().strftime('%Y%m%d')}.md",
            mime="text/markdown",
            key=f"download_{summary['channel_name']}"  # Unique key for each button
        )

    with col_export3:
        if st.button("📤 Post to Slack", key=f"post_{summary['channel_name']}", use_container_width=True):
            try:
                # Get services from session state or create new ones
                slack_token = st.session_state.get('slack_token')
                if not slack_token:
                    st.error("Slack token not available")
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


if __name__ == "__main__":
    main()
