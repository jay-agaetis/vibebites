# Slack Summary Streamer

AI-powered Slack channel summarization using Cohere and LangChain.

## Overview

This Streamlit application connects to your Slack workspace and generates intelligent summaries of channel conversations. It uses Cohere's LLM with a Map-Reduce pattern to extract:
- Key topics discussed
- Action items and owners
- Open questions
- Overall conversation tone

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment

Edit `.env` file and add your tokens:

```env
COHERE_API_KEY=your_cohere_api_key
SLACK_BOT_TOKEN=xoxb-your-slack-bot-token
```

**Getting Tokens:**
- **Cohere API Key**: Sign up at [Cohere Dashboard](https://dashboard.cohere.com/api-keys)
- **Slack Bot Token**: Create an app at [Slack API](https://api.slack.com/apps)

**Required Slack Bot Permissions:**
- `channels:history` - Read messages from public channels
- `channels:read` - View basic channel information
- `chat:write` - Post summaries back to Slack (optional, for "Post to Slack" feature)

### 3. Run the Application

```bash
streamlit run app.py
```

## Usage

1. Enter your API tokens in the sidebar (or configure in `.env`)
2. Select one or more public channels from the multi-select dropdown
3. Choose a date range (Yesterday, Today, Last 7 Days, or Custom)
4. (Optional) Enable auto-refresh and set interval
5. Click "Generate Summary"
6. View the AI-generated summary with extracted metadata (tabs for multiple channels)
7. Download as markdown or post directly to Slack

## Features

### Core Functionality
  - **Multi-Channel Support**: Process multiple Slack channels simultaneously
  - **Parallel Processing**: Summarize up to 3 channels concurrently
  - **AI-Powered Summarization**: Using Cohere's command-r7b-12-2024 model
  - **SQLite Caching**: Avoid redundant API calls
  - **Flexible Date Ranges**: Yesterday, Today, Last 7 Days, or Custom

### Auto-Refresh Scheduler
  - **Background Updates**: Automatically refresh summaries at configurable intervals
  - **Flexible Intervals**: Choose from 1h, 2h, 3h, 6h, 12h, or 24h
  - **Job Management**: View active schedules and cancel as needed

### Summary Output
  - **Markdown-Formatted Recaps**: Clean, readable summaries
  - **Extracted Topics**: Key discussion points identified
  - **Action Items**: With owners when mentioned
  - **Open Questions**: Unanswered queries from the conversation
  - **Tone Analysis**: Positive, negative, neutral, or mixed

### Sharing & Export
  - **Post to Slack**: Share summaries back to channels with beautiful formatting
  - **Markdown Export**: Download summaries for offline use
  - **Block Kit Formatting**: Professional Slack message layout

## Project Structure

```
vibebites/
├── app.py                       # Main Streamlit application
├── config.py                    # Configuration management
├── requirements.txt             # Python dependencies
├── LICENSE                      # MIT License
├── CHANGELOG.md                 # Version history
├── .env                         # Environment variables
├── src/
│   ├── services/
│   │   ├── slack_fetcher.py    # Slack API integration
│   │   ├── summarizer.py       # Cohere summarization engine
│   │   ├── storage.py          # SQLite database layer
│   │   └── scheduler.py        # Auto-refresh scheduler
│   └── utils/
│       └── helpers.py          # Date/time utilities
├── data/
│   └── summaries.db            # SQLite database (auto-created)
└── docs/
    ├── slack-prd.md            # Product requirements document
    └── IMPLEMENTATION_GUIDE.md # Technical documentation
```

## Commands

**Run the app:**
```bash
streamlit run app.py
```

**Install dependencies:**
```bash
pip install -r requirements.txt
```

## Architecture Notes

- **Map-Reduce Summarization**: Large message sets are chunked and summarized in parallel (map), then combined into a final summary (reduce)
- **Caching**: Summaries are stored in SQLite to avoid redundant API calls
- **Rate Limiting**: Slack API calls include delays to respect rate limits
- **Error Handling**: Graceful fallbacks for API failures and parsing errors

## Current Limitations

- Public channels only (no private channels or DMs)
- No PDF export (markdown only)
- No thread-specific summarization
- No sentiment trend analytics

## Future Enhancements

See `docs/slack-prd.md` and `CHANGELOG.md` for planned features including:
- Thread summarization
- PDF export
- Sentiment analytics dashboard
- Email digest delivery
- Slack `/summary` slash command
- Semantic search across summaries
