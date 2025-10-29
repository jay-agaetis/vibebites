# VibeBites - AI-Powered Slack Summaries

## Project Overview

This project is a Streamlit web application that generates AI-powered summaries of Slack channel conversations. It uses the Slack API to fetch messages from public channels, Cohere's large language models (LLMs) for summarization, and LangChain to implement a Map-Reduce pattern for processing large volumes of messages. The application caches generated summaries in a local SQLite database to improve performance and reduce redundant API calls.

The core functionality allows users to select a Slack channel, specify a date range, and generate a concise summary that includes key topics, action items, open questions, and the overall tone of the conversation.

## Building and Running

### 1. Install Dependencies

To set up the local development environment, install the required Python packages using pip:

```bash
pip install -r requirements.txt
```

### 2. Configure Environment

The application requires API keys for both Slack and Cohere. These should be stored in a `.env` file in the project root.

```env
# .env
COHERE_API_KEY=your_cohere_api_key
SLACK_BOT_TOKEN=xoxb-your-slack-bot-token
```

**Required Slack Bot Permissions:**
- `channels:history`: Read messages from public channels.
- `channels:read`: View basic channel information.

### 3. Run the Application

To start the Streamlit server, run the following command:

```bash
streamlit run app.py
```

The application will be accessible at `http://localhost:8501`.

## Development Conventions

*   **Architecture**: The application follows a modular architecture, with distinct services for:
    *   `slack_fetcher.py`: Interacting with the Slack API.
    *   `summarizer.py`: Handling the summarization logic with Cohere and LangChain.
    *   `storage.py`: Managing the SQLite database for caching.
*   **Summarization Strategy**: A Map-Reduce pattern is used for summarization. Messages are first summarized in chunks (map), and then the chunk summaries are combined into a final, comprehensive summary (reduce). This approach is effective for handling a large number of messages.
*   **Caching**: Summaries are cached in a SQLite database (`data/summaries.db`) to avoid re-processing the same data. The cache is keyed by channel ID and the time range of the messages.
*   **Configuration**: Application-level settings are managed in the `config.py` file, allowing for easy modification of parameters like the Cohere model, temperature, and chunk size.
*   **Error Handling**: The application includes error handling for common issues, such as invalid API tokens or the bot not being a member of a selected channel.
*   **User Interface**: The user interface is built with Streamlit, providing a simple and interactive way to use the application.
