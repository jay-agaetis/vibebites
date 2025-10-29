# Implementation Guide - Slack Summary Streamer

## Table of Contents
1. [Project Overview](#project-overview)
2. [Architecture](#architecture)
3. [Setup & Configuration](#setup--configuration)
4. [Implementation Details](#implementation-details)
5. [Key Components](#key-components)
6. [Troubleshooting & Fixes](#troubleshooting--fixes)
7. [Future Enhancements](#future-enhancements)

---

## Project Overview

**Slack Summary Streamer** is a Streamlit-based web application that generates AI-powered summaries of Slack channel conversations using Cohere's LLM and LangChain framework.

### Goals
- Automatically summarize Slack channel discussions
- Extract key topics, action items, questions, and conversation tone
- Provide a simple web interface for non-technical users
- Cache summaries to avoid redundant API calls

### Technology Stack
- **Frontend**: Streamlit (Python web framework)
- **LLM**: Cohere (`command-r7b-12-2024` model)
- **AI Framework**: LangChain (Map-Reduce summarization pattern)
- **Slack API**: Slack SDK for Python
- **Database**: SQLite (summary caching)
- **Language**: Python 3.10+

---

## Architecture

### High-Level Flow
```
User Input (Channel + Date Range)
    ↓
Slack Fetcher → Fetch messages from Slack API
    ↓
Message Chunking → Split into processable chunks
    ↓
Cohere Summarizer → Map-Reduce AI summarization
    ↓
Storage Layer → Cache in SQLite
    ↓
Streamlit UI → Display results
```

### Directory Structure
```
vibebites/
├── app.py                          # Main Streamlit application
├── config.py                       # Configuration & environment management
├── requirements.txt                # Python dependencies
├── README.md                       # User-facing setup guide
├── .env                           # Environment variables (API keys)
├── .gitignore                     # Git ignore rules
│
├── src/
│   ├── services/
│   │   ├── slack_fetcher.py       # Slack API integration
│   │   ├── summarizer.py          # Cohere Map-Reduce summarization
│   │   └── storage.py             # SQLite database operations
│   │
│   └── utils/
│       └── helpers.py             # Date/time utilities
│
├── data/
│   └── summaries.db               # SQLite database (auto-created)
│
└── docs/
    ├── slack-prd.md               # Original Product Requirements Document
    └── IMPLEMENTATION_GUIDE.md    # This file
```

---

## Setup & Configuration

### 1. Dependencies Installed
All dependencies are specified in `requirements.txt`:

```txt
# Core Dependencies
streamlit>=1.28.0
python-dotenv>=1.0.0

# LangChain & Cohere
langchain>=0.1.0
langchain-cohere>=0.1.0
langchain-community>=0.0.13
cohere>=5.0.0

# Slack Integration
slack-sdk>=3.23.0

# Data & Storage
pydantic>=2.0.0

# Utilities
python-dateutil>=2.8.2
```

**Installation:**
```bash
pip install -r requirements.txt
```

### 2. Environment Variables (.env)
The `.env` file contains sensitive API credentials:

```env
# Cohere AI API Key
COHERE_API_KEY=your_cohere_api_key_here

# Slack Bot Token (Primary - Recommended)
SLACK_BOT_TOKEN=xoxb-your-bot-token-here

# Slack User Tokens (Optional fallback)
SLACK_ACCESS_TOKEN=xoxe.xoxp-...
SLACK_REFRESH_TOKEN=xoxe-1-My0x...
```

**Token Types:**
- **Bot Token (`xoxb-`)**: Static, no expiration, designed for apps
- **User Access Token (`xoxe.xoxp-`)**: Rotating token, requires refresh logic
- **User Refresh Token (`xoxe-1-`)**: Used to refresh expired access tokens

**Recommendation:** Use Bot Token for simplicity and stability.

### 3. Slack App Configuration

#### Required Bot Token Scopes:
- `channels:history` - Read messages from public channels
- `channels:read` - View basic channel information

#### Setup Steps:
1. Go to https://api.slack.com/apps
2. Create a new app or select existing
3. Navigate to "OAuth & Permissions"
4. Add bot token scopes (listed above)
5. Install app to workspace
6. Copy "Bot User OAuth Token" (starts with `xoxb-`)
7. Invite bot to channels: `/invite @YourBotName`

### 4. Cohere API Configuration

#### Getting API Key:
1. Sign up at https://dashboard.cohere.com/
2. Navigate to API Keys section
3. Generate a new API key
4. Copy key to `.env` file

#### Model Selection:
**Current Model**: `command-r7b-12-2024`

**Why this model?**
- Previous models (`command`, `command-r`, `command-r-plus`) were deprecated September 15, 2025
- `command-r7b-12-2024` is the current stable release
- "r7b" indicates 7 billion parameter model
- Date suffix ensures version stability

---

## Implementation Details

### 1. Configuration Management (`config.py`)

**Purpose**: Centralized configuration and environment variable management

**Key Features:**
- Loads environment variables using `python-dotenv`
- Provides application-wide settings
- Validates required configuration on import
- Supports both bot tokens and user tokens

**Configuration Class:**
```python
class Config:
    # API Keys
    COHERE_API_KEY = os.getenv("COHERE_API_KEY")
    SLACK_BOT_TOKEN = os.getenv("SLACK_BOT_TOKEN")
    SLACK_ACCESS_TOKEN = os.getenv("SLACK_ACCESS_TOKEN")
    SLACK_REFRESH_TOKEN = os.getenv("SLACK_REFRESH_TOKEN")

    # Database
    DATABASE_PATH = "data/summaries.db"

    # Cohere Settings
    COHERE_MODEL = "command-r7b-12-2024"
    COHERE_TEMPERATURE = 0.3
    COHERE_MAX_TOKENS = 500

    # Slack Settings
    MAX_MESSAGES_PER_FETCH = 1000

    # Chunking Settings
    CHUNK_SIZE = 50  # Messages per chunk
    CHUNK_OVERLAP = 5
```

**Validation Logic:**
- Checks for required API keys on startup
- Prints warnings if configuration is incomplete
- Accepts either bot token or access token

---

### 2. Slack Integration (`src/services/slack_fetcher.py`)

**Purpose**: Fetch messages from Slack channels using official SDK

**Key Methods:**

#### `__init__(bot_token: str)`
- Initializes Slack WebClient
- Validates token with `auth_test()`
- Raises error if token is invalid

#### `get_channels() -> List[Dict]`
- Fetches all public channels bot has access to
- Returns list of `{"id": "C123", "name": "general"}`
- Handles pagination with cursors

#### `fetch_messages(channel_id, start_ts, end_ts, limit) -> List[Dict]`
- Fetches messages within time range
- Filters out bot messages and system messages
- Returns clean list of `{"user": "U123", "text": "...", "ts": "..."}`
- Implements rate limiting (1 req/sec)
- Sorts messages chronologically

#### `get_channel_name(channel_id) -> str`
- Resolves channel ID to human-readable name

**Error Handling:**
- `not_in_channel`: Bot not invited to channel
- Rate limiting: Automatic delays between requests
- Invalid tokens: Clear error messages

---

### 3. Summarization Engine (`src/services/summarizer.py`)

**Purpose**: Generate AI summaries using Cohere with Map-Reduce pattern

**Architecture Pattern: Map-Reduce**

```
Large Message Set
    ↓
Split into Chunks (Map Phase)
    ↓
Summarize Each Chunk → [Summary 1, Summary 2, ..., Summary N]
    ↓
Combine Summaries (Reduce Phase)
    ↓
Final Comprehensive Summary
```

**Key Components:**

#### Prompts

**Map Prompt** (Chunk Summarization):
```
You are a Slack recap assistant. Summarize this chat slice in 3-5 bullet points.
Include: main topics, decisions/actions, open questions, and tone.
Return only markdown bullets.

Messages:
{text}

Summary:
```

**Reduce Prompt** (Final Recap):
```
Combine the chunk summaries into a single recap.

Chunk Summaries:
{text}

Create a comprehensive summary with:
1. Top topics (list)
2. Key decisions/actions with owners if mentioned (list)
3. Open questions (list)
4. Overall tone (one word: positive/neutral/negative/mixed)

Return as markdown followed by a JSON block:
{
  "topics": ["topic1", "topic2"],
  "actions": [{"text": "action", "owner": "person"}],
  "open_questions": ["question1"],
  "tone": "positive"
}
```

#### Methods

**`__init__(api_key, model, temperature, chunk_size, chunk_overlap)`**
- Initializes ChatCohere LLM
- Configures chunking parameters

**`summarize_messages(messages, channel_name) -> Dict`**
- Main entry point for summarization
- Routes to direct or map-reduce based on message count
- Returns structured summary dict

**`_messages_to_documents(messages) -> List[Document]`**
- Converts Slack messages to LangChain Document format
- Chunks messages with overlap for context preservation

**`_summarize_map_reduce(docs, channel_name) -> Dict`**
- Uses LangChain's `load_summarize_chain` with `chain_type="map_reduce"`
- Processes large message sets efficiently

**`_summarize_direct(docs, channel_name) -> Dict`**
- Direct summarization for small message counts (<50)
- Skips map phase for efficiency

**`_parse_summary_response(response_text) -> Dict`**
- Extracts markdown and JSON from LLM response
- Graceful fallback on parsing errors
- Returns structured data: topics, actions, questions, tone

**Output Schema:**
```python
{
    "markdown": "# Summary text...",
    "topics": ["topic1", "topic2"],
    "actions": [
        {"text": "Deploy v2.0", "owner": "John"}
    ],
    "open_questions": ["Who handles QA?"],
    "tone": "positive"
}
```

---

### 4. Storage Layer (`src/services/storage.py`)

**Purpose**: SQLite-based caching for generated summaries

**Database Schema:**
```sql
CREATE TABLE summaries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    channel_id TEXT NOT NULL,
    channel_name TEXT NOT NULL,
    time_start INTEGER NOT NULL,
    time_end INTEGER NOT NULL,
    last_refresh_ts INTEGER NOT NULL,
    topics TEXT,                    -- JSON array
    actions TEXT,                   -- JSON array
    open_questions TEXT,            -- JSON array
    tone TEXT,
    markdown TEXT,
    last_seen_ts TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(channel_id, time_start, time_end)
)
```

**Key Methods:**

**`save_summary(summary: Dict) -> int`**
- Insert or update summary (upsert)
- Uses `ON CONFLICT` to handle duplicates
- Serializes JSON fields (topics, actions, questions)

**`get_summary(channel_id, time_start, time_end) -> Optional[Dict]`**
- Retrieve specific summary by channel and time range
- Deserializes JSON fields

**`get_latest_summary(channel_id) -> Optional[Dict]`**
- Get most recent summary for a channel

**`get_all_summaries(channel_id=None) -> List[Dict]`**
- List all summaries, optionally filtered by channel

**Design Decisions:**
- **Why SQLite?** Lightweight, no server setup, perfect for local apps
- **JSON Storage**: Flexible schema for extracted metadata
- **Unique Constraint**: Prevents duplicate summaries for same time range
- **Auto-creation**: Database and tables created automatically on first run

---

### 5. Utility Functions (`src/utils/helpers.py`)

**Purpose**: Date/time manipulation and formatting

**Key Functions:**

**`get_date_range(range_type, custom_start, custom_end) -> (float, float)`**
- Converts human-readable ranges to Unix timestamps
- Supported types: "Today", "Yesterday", "Last 7 Days", "Custom"
- Returns tuple of (start_timestamp, end_timestamp)

**`format_timestamp(ts: float) -> str`**
- Converts Unix timestamp to readable string
- Format: "YYYY-MM-DD HH:MM:SS"

**`format_date_range(start_ts, end_ts) -> str`**
- Formats date range for display
- Single day: "Oct 29, 2025"
- Range: "Oct 22, 2025 - Oct 29, 2025"

**`get_current_timestamp() -> int`**
- Returns current Unix timestamp as integer

**`chunk_list(items, chunk_size) -> List[List]`**
- Generic list chunking utility

---

### 6. Streamlit Application (`app.py`)

**Purpose**: User interface and application orchestration

**UI Layout:**

```
┌─────────────────────────────────────────────┐
│ Sidebar (⚙️ Configuration)                   │
│  - Slack Bot Token Input                    │
│  - Cohere API Key Input                     │
└─────────────────────────────────────────────┘

┌─────────────────────────────────────────────┐
│ Main Area                                   │
│                                             │
│ 📺 Channel Selection  │  📅 Date Range      │
│  - Dropdown list      │   - Yesterday       │
│                       │   - Today           │
│                       │   - Last 7 Days     │
│                       │   - Custom          │
│                                             │
│ [🔄 Generate Summary] [🗑️ Clear]            │
│                                             │
│ 📊 Summary Display                          │
│  - Metadata Cards (Topics, Actions, Tone)  │
│  - Full Markdown Summary                   │
│  - Extracted Topics                        │
│  - Action Items with Owners                │
│  - Open Questions                          │
│  - [📥 Download Markdown]                   │
└─────────────────────────────────────────────┘
```

**Application Flow:**

1. **Initialization**
   - Load configuration from `.env`
   - Initialize session state
   - Display warning if tokens missing

2. **Service Setup**
   - Create SlackFetcher instance
   - Create SlackSummarizer instance
   - Create SummaryStorage instance
   - Handle initialization errors gracefully

3. **Channel Loading**
   - Fetch available channels on first load
   - Cache in session state
   - Display in dropdown

4. **User Input**
   - Channel selection (dropdown)
   - Date range selection (radio + date pickers)

5. **Summary Generation**
   - Check for cached summary first
   - If cached, display with "cached" indicator
   - If not cached:
     - Fetch messages from Slack
     - Display progress with spinners
     - Generate summary with Cohere
     - Save to database
     - Display results

6. **Results Display**
   - Summary header with channel and date
   - Metadata cards (topics count, actions count, tone)
   - Full markdown content
   - Sidebar with extracted metadata
   - Download button for markdown export

**Session State Management:**
```python
st.session_state.channels        # Cached channel list
st.session_state.summary_result  # Current summary being displayed
```

**Error Handling:**
- Token validation errors → Clear instructions
- Channel fetch errors → Retry suggestions
- Summarization errors → Full error details
- API rate limiting → Automatic delays

---

## Troubleshooting & Fixes

### Issue 1: Cohere Model Deprecation

**Problem:**
```
status_code: 404, body: {'message': "model 'command' was removed on September 15, 2025"}
```

**Root Cause:**
- Cohere deprecated older models (`command`, `command-r`, `command-r-plus`)
- Model naming convention changed to include version dates

**Solution:**
1. Created test script to identify working models
2. Updated `config.py` to use `command-r7b-12-2024`
3. Verified model availability before deployment

**Test Script Used:**
```python
import cohere
from config import Config

co = cohere.Client(Config.COHERE_API_KEY)

models = ["command-r7b-12-2024", "command-r-08-2024", ...]

for model in models:
    try:
        co.chat(model=model, message="test", max_tokens=10)
        print(f"✓ {model} works")
        break
    except Exception as e:
        print(f"✗ {model} failed")
```

**Prevention:**
- Use dated model versions for stability
- Monitor Cohere's deprecation announcements
- Build fallback logic for model selection

---

### Issue 2: Token Type Confusion

**Problem:**
User provided access token (`xoxe.xoxp-`) and refresh token instead of bot token.

**Difference Between Token Types:**

| Feature | Bot Token (`xoxb-`) | User Access Token (`xoxe.xoxp-`) |
|---------|---------------------|----------------------------------|
| Expiration | Never expires | Expires, needs refresh |
| Permissions | Bot scopes only | User's full permissions |
| Identity | Acts as bot | Acts as user |
| Setup | Simple | Requires refresh logic |
| Use Case | Apps/automation | User-specific actions |

**Solution:**
1. Updated `config.py` to accept both token types
2. Modified app to prioritize bot token
3. Documented difference in README
4. Recommended bot token for simplicity

**Configuration Logic:**
```python
# Prioritize bot token, fall back to access token
default_token = Config.SLACK_BOT_TOKEN or Config.SLACK_ACCESS_TOKEN or ""
```

---

### Issue 3: Bot Not Member of Channel

**Problem:**
```
Error: not_in_channel - Bot is not a member of this channel
```

**Solution:**
1. Improved error message with instructions
2. Added documentation about inviting bot
3. Updated UI to show warning

**How to Invite Bot:**
- In channel: Type `/invite @YourBotName`
- Or: Channel settings → Integrations → Add apps

---

## Future Enhancements

### Planned Features (from PRD)

#### 1. Auto-Refresh Scheduler
**Status:** Deferred (not in MVP)

**Implementation Plan:**
- Use APScheduler for background jobs
- Configurable intervals (1h, 2h, 3h)
- Store schedule preferences in SQLite
- Display last refresh time in UI

**Code Structure:**
```python
from apscheduler.schedulers.background import BackgroundScheduler

def scheduled_summary_update(channel_id, date_range):
    # Fetch + summarize + save
    pass

scheduler = BackgroundScheduler()
scheduler.add_job(
    scheduled_summary_update,
    'interval',
    hours=3,
    args=[channel_id, date_range]
)
```

#### 2. Multi-Channel Parallel Processing
**Status:** Deferred

**Implementation:**
- Allow selecting multiple channels
- Process summaries in parallel using ThreadPoolExecutor
- Display progress for each channel

#### 3. Export to PDF
**Status:** Deferred

**Implementation:**
- Use `reportlab` or `weasyprint`
- Generate styled PDF from markdown
- Include metadata in header

#### 4. Post Summary to Slack
**Status:** Deferred

**Implementation:**
- Add `chat:write` scope to bot
- Button to post summary to channel
- Format as Slack blocks for better display

#### 5. Thread Summarization
**Status:** Future enhancement

**Implementation:**
- Extend `fetch_messages` to include thread replies
- Group messages by thread
- Summarize threads separately

#### 6. Sentiment Analytics Dashboard
**Status:** Future enhancement

**Implementation:**
- Track tone over time
- Visualize with plotly/matplotlib
- Compare channels

#### 7. Token Refresh Logic
**Status:** Optional (only if using user tokens)

**Implementation:**
```python
def refresh_slack_token():
    response = requests.post(
        "https://slack.com/api/oauth.v2.access",
        data={
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "grant_type": "refresh_token",
            "refresh_token": Config.SLACK_REFRESH_TOKEN
        }
    )
    new_token = response.json()["access_token"]
    # Update .env file
```

---

## Development Commands

### Running the Application
```bash
# Start Streamlit app
streamlit run app.py

# Run on specific port
streamlit run app.py --server.port 8080

# Run with auto-reload on code changes (default)
streamlit run app.py
```

### Database Management
```bash
# View database contents
sqlite3 data/summaries.db

# List all summaries
sqlite3 data/summaries.db "SELECT channel_name, time_start, time_end FROM summaries;"

# Clear all summaries
sqlite3 data/summaries.db "DELETE FROM summaries;"

# Delete database
rm data/summaries.db
```

### Testing Individual Components
```python
# Test Slack fetcher
python -c "
from src.services.slack_fetcher import SlackFetcher
from config import Config
fetcher = SlackFetcher(Config.SLACK_BOT_TOKEN)
print(fetcher.get_channels())
"

# Test Cohere summarizer
python -c "
from src.services.summarizer import SlackSummarizer
from config import Config
summarizer = SlackSummarizer(Config.COHERE_API_KEY)
messages = [{'user': 'U1', 'text': 'Hello', 'ts': '123'}]
print(summarizer.summarize_messages(messages, 'test'))
"

# Test storage
python -c "
from src.services.storage import SummaryStorage
storage = SummaryStorage('data/summaries.db')
print(storage.get_all_summaries())
"
```

### Dependency Management
```bash
# Install dependencies
pip install -r requirements.txt

# Update dependencies
pip install --upgrade -r requirements.txt

# Freeze current versions
pip freeze > requirements.txt

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows
```

---

## Security Best Practices

### API Keys
✅ **DO:**
- Store in `.env` file (never commit to git)
- Use `.gitignore` to exclude `.env`
- Rotate keys periodically
- Use bot tokens for apps

❌ **DON'T:**
- Hardcode in source code
- Share in documentation
- Commit to version control
- Use user tokens unnecessarily

### Database
✅ **DO:**
- Use parameterized queries (already implemented)
- Validate user input
- Limit query results

❌ **DON'T:**
- Build SQL queries with string concatenation
- Store plaintext passwords (if adding auth)

### Slack Permissions
✅ **DO:**
- Request minimal scopes needed
- Document required permissions
- Use bot tokens for automation

❌ **DON'T:**
- Request admin scopes unnecessarily
- Use user tokens for automation
- Store tokens in client-side code

---

## Performance Optimization

### Current Optimizations
1. **SQLite Caching**: Avoid redundant API calls
2. **Message Chunking**: Process large conversations efficiently
3. **Rate Limiting**: Respect Slack API limits (1 req/sec)
4. **Session State**: Cache channel list in Streamlit

### Potential Improvements
1. **Redis Cache**: For multi-user deployments
2. **Background Workers**: Offload summarization to Celery
3. **Streaming**: Stream summary generation progressively
4. **Batch Processing**: Summarize multiple channels in parallel

---

## API Rate Limits

### Slack API
- **Tier 3**: 50+ requests per minute (typical for bots)
- **conversations.history**: Rate limit tier 3
- **Current Implementation**: 1 request/second delay

### Cohere API
- **Free Tier**: 100 requests/minute
- **Production Tier**: Higher limits with paid plan
- **Current Implementation**: No explicit rate limiting (add if needed)

---

## Deployment Options

### Local Deployment (Current)
```bash
streamlit run app.py
```

### Streamlit Cloud (Free)
1. Push to GitHub
2. Connect to https://share.streamlit.io
3. Add secrets via Streamlit UI
4. Deploy

### Docker Deployment
```dockerfile
FROM python:3.10-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["streamlit", "run", "app.py", "--server.port", "8080"]
```

### Heroku Deployment
- Add `Procfile`: `web: streamlit run app.py --server.port $PORT`
- Set config vars for API keys
- Deploy via Git

---

## Testing Strategy

### Unit Tests (Recommended)
```python
# tests/test_summarizer.py
def test_empty_messages():
    summarizer = SlackSummarizer(api_key="test")
    result = summarizer.summarize_messages([], "test")
    assert result["markdown"] == "No messages found in the selected time range."

# tests/test_storage.py
def test_save_and_retrieve():
    storage = SummaryStorage(":memory:")
    summary = {...}
    storage.save_summary(summary)
    retrieved = storage.get_summary(channel_id, start, end)
    assert retrieved["markdown"] == summary["markdown"]
```

### Integration Tests
- Test full flow: Fetch → Summarize → Store → Display
- Mock Slack API responses
- Mock Cohere API responses

### Manual Testing Checklist
- [ ] Token validation works
- [ ] Channel list loads
- [ ] Date range selection works
- [ ] Summary generation succeeds
- [ ] Caching works correctly
- [ ] Error messages are clear
- [ ] Export downloads file
- [ ] UI is responsive

---

## Changelog

### Version 1.0 (MVP) - October 29, 2025
- ✅ Initial project scaffold
- ✅ Slack integration (fetch messages)
- ✅ Cohere summarization (Map-Reduce)
- ✅ SQLite caching
- ✅ Streamlit UI
- ✅ Date range selection
- ✅ Manual refresh
- ✅ Markdown export
- ✅ Fixed Cohere model deprecation
- ✅ Added bot token support
- ✅ Comprehensive documentation

### Deferred Features
- ⏳ Auto-refresh scheduler
- ⏳ Multi-channel processing
- ⏳ PDF export
- ⏳ Post to Slack
- ⏳ Thread summarization
- ⏳ Sentiment analytics

---

## Contributors
- Initial Implementation: Claude Code AI Assistant
- Product Requirements: Team Caffeine Ate
- Project Lead: [Your Name]

---

## License
[Add your license here]

---

## Support & Resources

### Documentation
- Slack API: https://api.slack.com/docs
- Cohere Docs: https://docs.cohere.com/
- LangChain Docs: https://python.langchain.com/
- Streamlit Docs: https://docs.streamlit.io/

### Getting Help
- GitHub Issues: [Your repo]/issues
- Slack Community: [Your workspace]
- Email: [Your email]

---

**Last Updated:** October 29, 2025
**Version:** 1.0.0
**Status:** Production Ready (MVP)
