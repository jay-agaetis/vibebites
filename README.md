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

### 3. Run the Application

```bash
streamlit run app.py
```

## Usage

1. Enter your API tokens in the sidebar (or configure in `.env`)
2. Select a public channel from the dropdown
3. Choose a date range (Yesterday, Today, Last 7 Days, or Custom)
4. Click "Generate Summary"
5. View the AI-generated summary with extracted metadata
6. Download the summary as markdown

## Features

- **Core Functionality:**
  - Fetch messages from public Slack channels
  - AI-powered summarization using Cohere
  - SQLite caching for generated summaries
  - Date range selection
  - Manual refresh

- **Summary Output:**
  - Markdown-formatted recap
  - Extracted topics
  - Action items with owners
  - Open questions
  - Conversation tone analysis

## Project Structure

```
vibebites/
├── app.py                      # Main Streamlit application
├── config.py                   # Configuration management
├── requirements.txt            # Python dependencies
├── .env                        # Environment variables
├── src/
│   ├── services/
│   │   ├── slack_fetcher.py   # Slack API integration
│   │   ├── summarizer.py      # Cohere summarization engine
│   │   └── storage.py         # SQLite database layer
│   └── utils/
│       └── helpers.py         # Date/time utilities
├── data/
│   └── summaries.db           # SQLite database (auto-created)
└── docs/
    └── slack-prd.md           # Product requirements document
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

## Limitations (Current MVP)

- Public channels only (no private channels or DMs)
- Manual refresh only (no auto-scheduling)
- Single channel processing (no parallel multi-channel)
- Basic export (markdown only, no PDF)

## Future Enhancements

See `docs/slack-prd.md` for planned features including:
- Auto-refresh scheduler
- Thread summarization
- Sentiment analytics
- Email digests
- Slack command integration
