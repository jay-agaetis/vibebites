import streamlit as st
from datetime import datetime, date
import sys
import os
import random
import requests
import json

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from services.slack_fetcher import SlackFetcher
from services.summarizer import SlackSummarizer
from services.storage import SummaryStorage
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
if 'summary_result' not in st.session_state:
    st.session_state.summary_result = None

def get_weather_description():
    """Fetches a brief description of the current weather from Open-Meteo.com for Mumbai, India."""
    try:
        # Using coordinates for Mumbai, India
        latitude = 19.076090
        longitude = 72.877426
        url = f"https://api.open-meteo.com/v1/forecast?latitude={latitude}&longitude={longitude}&current_weather=true"
        response = requests.get(url)
        response.raise_for_status()  # Raise an exception for HTTP errors
        weather_data = response.json()

        if "current_weather" in weather_data:
            temperature = weather_data["current_weather"]["temperature"]
            weathercode = weather_data["current_weather"]["weathercode"]

            # Map weather codes to descriptions (simplified)
            weather_codes = {
                0: "Clear sky",
                1: "Mostly clear",
                2: "Partly cloudy",
                3: "Overcast",
                45: "Fog",
                48: "Depositing rime fog",
                51: "Drizzle light",
                53: "Drizzle moderate",
                55: "Drizzle dense intensity",
                56: "Freezing Drizzle light",
                57: "Freezing Drizzle dense intensity",
                61: "Rain slight",
                63: "Rain moderate",
                65: "Rain heavy intensity",
                66: "Freezing Rain light",
                67: "Freezing Rain heavy intensity",
                71: "Snow fall slight",
                73: "Snow fall moderate",
                75: "Snow fall heavy intensity",
                77: "Snow grains",
                80: "Rain showers slight",
                81: "Rain showers moderate",
                82: "Rain showers violent",
                85: "Snow showers slight",
                86: "Snow showers heavy",
                95: "Thunderstorm slight or moderate",
                96: "Thunderstorm with slight hail",
                99: "Thunderstorm with heavy hail"
            }
            description = weather_codes.get(weathercode, "Unknown weather")
            return f"{description}, {temperature}°C"
        return "Weather data not available."
    except requests.exceptions.RequestException as e:
        return f"Error fetching weather: {e}"
    except Exception as e:
        return f"An unexpected error occurred: {e}"

def get_recommendations(mood_score: int, weather_description: str, summarizer_obj) -> dict:
    """Generates food and song recommendations based on mood score, weather, day, and time using an LLM prompt."""
    current_time = datetime.now().strftime("%H:%M")
    current_day = datetime.now().strftime("%A")

    prompt = f"""Given the following information:
- Current Weather: {weather_description}
- Mood Score: {mood_score}/100
- Day of the week: {current_day}
- Time of day: {current_time}
- Target audience: Indian palate and young generation

Suggest one food item and one song to listen to. The food should be suitable for an Indian palate and the young generation, considering the weather, mood, day, and time. The song should be popular among the young generation in India, considering the mood. Provide the output in a JSON format with 'food' and 'song' keys.

Example:
{{"food": "Butter Chicken with Naan", "song": "Kesariya - Brahmastra"}}
"""

    try:
        response = summarizer_obj.llm.invoke(prompt)
        raw_response_content = response.content

        # Extract JSON string from markdown code block
        json_start = raw_response_content.find("```json")
        json_end = raw_response_content.rfind("```")

        if json_start != -1 and json_end != -1:
            json_string = raw_response_content[json_start + len("```json"):json_end].strip()
        else:
            json_string = raw_response_content.strip() # Fallback if no markdown block

        recommendations = json.loads(json_string)
        return recommendations
    except json.JSONDecodeError as e:
        st.error(f"Error parsing LLM recommendations (JSONDecodeError): {e}. Raw response: {response.content}")
        return {"food": "No food recommendation available.", "songs": "No song recommendation available."}
    except Exception as e:
        st.error(f"Error generating recommendations: {str(e)}")
        return {"food": "No food recommendation available.", "songs": "No song recommendation available."}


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

        # Channel selector
        channel_options = {ch["name"]: ch["id"] for ch in st.session_state.channels}
        selected_channel_name = st.selectbox(
            "Select a channel",
            options=list(channel_options.keys()),
            help="Choose a public channel to summarize"
        )
        selected_channel_id = channel_options[selected_channel_name]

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
        if st.session_state.summary_result:
            clear_btn = st.button("🗑️ Clear", use_container_width=True)
            if clear_btn:
                st.session_state.summary_result = None
                st.rerun()

    # Generate summary
    if generate_btn:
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

            # Check for cached summary
            cached = storage.get_summary(selected_channel_id, int(start_ts), int(end_ts))

            if cached:
                st.info("📦 Using cached summary. Click again to force refresh.")
                st.session_state.summary_result = cached
            else:
                with st.spinner("Fetching messages..."):
                    messages = fetcher.fetch_messages(
                        channel_id=selected_channel_id,
                        start_ts=start_ts,
                        end_ts=end_ts,
                        limit=Config.MAX_MESSAGES_PER_FETCH
                    )

                if not messages:
                    st.warning("No messages found in the selected time range.")
                    return

                st.success(f"Fetched {len(messages)} messages")

                with st.spinner("Generating summary with Cohere AI..."):
                    summary_data = summarizer.summarize_messages(
                        messages=messages,
                        channel_name=selected_channel_name
                    )

                # Prepare summary for storage
                summary_record = {
                    "channel_id": selected_channel_id,
                    "channel_name": selected_channel_name,
                    "time_start": int(start_ts),
                    "time_end": int(end_ts),
                    "last_refresh_ts": get_current_timestamp(),
                    "topics": summary_data.get("topics", []),
                    "actions": summary_data.get("actions", []),
                    "open_questions": summary_data.get("open_questions", []),
                    "tone": summary_data.get("tone", "neutral"),
                    "mood_score": summary_data.get("mood_score", 50),
                    "markdown": summary_data.get("markdown", ""),
                    "last_seen_ts": messages[-1]["ts"] if messages else ""
                }

                # Save to database
                storage.save_summary(summary_record)
                st.session_state.summary_result = summary_record
                st.success("Summary generated!")

        except Exception as e:
            st.error(f"Error generating summary: {str(e)}")
            return

    # Display summary
    if st.session_state.summary_result:
        st.divider()
        summary = st.session_state.summary_result

        # Header
        st.header(f"📊 Summary: #{summary['channel_name']}")
        st.caption(format_date_range(summary['time_start'], summary['time_end']))

        # Metadata cards
        col_meta1, col_meta2, col_meta3, col_meta4 = st.columns(4)

        with col_meta1:
            st.metric("Topics", len(summary['topics']))

        with col_meta2:
            st.metric("Action Items", len(summary['actions']))

        with col_meta3:
            tone_emoji = {"positive": "😊", "negative": "😟", "neutral": "😐", "mixed": "🤔"}
            st.metric("Tone", f"{tone_emoji.get(summary['tone'], '😐')} {summary['tone'].title()}")

        with col_meta4:
            st.metric("Mood Score", f"{summary.get('mood_score', 50)}%")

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

        # Export section
        st.divider()
        col_export1, col_export2 = st.columns([3, 1])

        with col_export2:
            st.download_button(
                label="📥 Download Markdown",
                data=summary['markdown'],
                file_name=f"slack_summary_{summary['channel_name']}_{datetime.now().strftime('%Y%m%d')}.md",
                mime="text/markdown"
            )

        st.divider()
        st.subheader("✨ Recommendations")

        weather_description = get_weather_description()
        st.info(f"Current Weather: {weather_description}")

        recommendations = get_recommendations(summary.get('mood_score', 50), weather_description, summarizer)

        st.write("**Food Recommendation:**", recommendations["food"])
        st.write("**Song Recommendation:**", recommendations["song"])

    st.divider()
    st.subheader("🚀 Commands")
    command_input = st.text_input("Enter a command (e.g., /reminder <message>, /poll <question>)", key="command_input")

    if command_input.startswith("/reminder"):
        reminder_message = command_input.replace("/reminder", "").strip()
        if reminder_message:
            if 'reminders' not in st.session_state:
                st.session_state.reminders = []
            st.session_state.reminders.append(reminder_message)
            st.success(f"Reminder added: {reminder_message}")
        else:
            st.warning("Please provide a message for the reminder.")

    elif command_input.startswith("/poll"):
        poll_question = command_input.replace("/poll", "").strip()
        if poll_question:
            st.info(f"Generating poll for: {poll_question}")
            poll_prompt = f"""Generate a poll with 3-4 options for the following question: '{poll_question}'.
            Provide the output in a JSON format with 'question' and 'options' (list of strings) keys.
            Example:
            {{"question": "What is your favorite color?", "options": ["Red", "Blue", "Green", "Yellow"]}}
            """
            try:
                poll_response = summarizer.llm.invoke(poll_prompt)
                raw_poll_response_content = poll_response.content
                
                json_start = raw_poll_response_content.find("```json")
                json_end = raw_poll_response_content.rfind("```")

                if json_start != -1 and json_end != -1:
                    json_string = raw_poll_response_content[json_start + len("```json"):json_end].strip()
                else:
                    json_string = raw_poll_response_content.strip() # Fallback if no markdown block

                poll_data = json.loads(json_string)
                st.write("**Poll Question:**", poll_data["question"])
                for i, option in enumerate(poll_data["options"]):
                    st.write(f"**Option {i+1}:** {option}")
            except json.JSONDecodeError as e:
                st.error(f"Error parsing LLM poll response (JSONDecodeError): {e}. Raw response: {poll_response.content}")
            except Exception as e:
                st.error(f"Error generating poll: {str(e)}")
        else:
            st.warning("Please provide a question for the poll.")

    # Display reminders
    if 'reminders' in st.session_state and st.session_state.reminders:
        st.subheader("🔔 Active Reminders")
        for i, reminder in enumerate(st.session_state.reminders):
            st.write(f"- {reminder}")


if __name__ == "__main__":
    main()
