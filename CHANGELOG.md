# Changelog

All notable changes to the Slack Summary Streamer project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.0.0] - 2025-10-29

### Added
- **Multi-Channel Support**: Process and summarize multiple Slack channels simultaneously
  - Multi-select channel picker in UI
  - Parallel processing using ThreadPoolExecutor (up to 3 channels concurrently)
  - Progress indicators showing status for each channel
  - Tab-based display for viewing multiple summaries
- **Auto-Refresh Scheduler**: Automatically update summaries at configurable intervals
  - APScheduler integration for background jobs
  - Configurable refresh intervals (1h, 2h, 3h, 6h, 12h, 24h)
  - Enable/disable toggle in sidebar
  - View active scheduled jobs
  - Cancel all schedules button
- **Post to Slack**: Share summaries back to Slack channels
  - Format summaries as Slack Block Kit messages
  - Professional formatting with metrics, topics, and action items
  - One-click posting from summary view
  - Error handling for missing `chat:write` scope
- **MIT License**: Added open-source MIT license

### Changed
- Session state now stores multiple summaries in a dictionary (was single summary)
- UI restructured to support tabs for multiple channel views
- Export buttons now have unique keys to prevent conflicts
- Tokens stored in session state for use in callbacks

### Technical Details
- New module: `src/services/scheduler.py` - APScheduler wrapper
- New dependency: `APScheduler>=3.10.0`
- Enhanced `slack_fetcher.py` with `post_message()` and `format_summary_blocks()`
- Updated `config.py` with scheduler settings
- Background refresh callback for scheduled updates

### Documentation
- Added CHANGELOG.md
- Will update IMPLEMENTATION_GUIDE.md with new features

---

## [1.0.0] - 2025-10-29

### Added
- Initial MVP release
- Slack channel message fetching with date range filtering
- AI-powered summarization using Cohere (command-r7b-12-2024)
- Map-Reduce pattern for efficient message processing
- SQLite caching for generated summaries
- Streamlit web interface
- Extract topics, action items, questions, and conversation tone
- Markdown export functionality
- Complete documentation (README.md, IMPLEMENTATION_GUIDE.md)
- Git repository initialization
- Published to GitHub

### Technical Stack
- Streamlit (UI)
- LangChain + Cohere (AI summarization)
- Slack SDK (API integration)
- SQLite (storage)
- Python 3.10+

### Known Issues
- None reported

---

## [Unreleased]

### Planned Features
- Thread summarization
- PDF export
- Sentiment analytics dashboard
- Email digest delivery
- Slack `/summary` slash command
- Semantic search across summaries
