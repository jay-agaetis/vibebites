# 🎵 VibeBites - Slack Conversation Intelligence

AI-powered Slack channel summarization with a beautiful dashboard interface. Track conversations, extract insights, and stay on top of what matters.

## ✨ Overview

VibeBites transforms your Slack workspace into an intelligence dashboard. Subscribe to channels, generate AI-powered summaries, and visualize conversation trends - all through an intuitive card-based interface.

**Key Features:**
- 🎯 **Card-Based Dashboard** - Visual summary cards for all subscribed channels
- 📊 **Analytics Dashboard** - Track conversation trends and metrics
- ⚙️ **Settings Management** - Centralized configuration for channels and API credentials
- 🔄 **Auto-Refresh** - Automated summary generation at scheduled intervals
- 📤 **Multi-Format Export** - Download summaries as Markdown, JSON, or CSV
- 🤖 **AI Insights** - Automatic detection of urgent items, blockers, and key decisions

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the Application

```bash
streamlit run app.py
```

### 3. Initial Setup

1. Navigate to **Settings** page
2. Enter your **Slack Bot Token** and **Cohere API Key**
3. Subscribe to Slack channels you want to track
4. Generate your first summaries
5. Return to dashboard to view summary cards

## 🔑 Getting Your API Tokens

### Slack Bot Token
1. Visit [Slack API](https://api.slack.com/apps)
2. Create a new app or select existing
3. Navigate to **OAuth & Permissions**
4. Add these Bot Token Scopes:
   - `channels:history` - Read messages from public channels
   - `channels:read` - View basic channel information
   - `chat:write` - Post summaries back to channels (optional)
5. Install app to workspace
6. Copy the **Bot User OAuth Token** (starts with `xoxb-`)

### Cohere API Key
1. Sign up at [Cohere Dashboard](https://dashboard.cohere.com/api-keys)
2. Create a new API key
3. Copy the key for configuration

## 📱 Application Structure

### Main Pages

#### 1. 🏠 Dashboard (`app.py`)
The main landing page with a card-based interface:
- **Visual Summary Cards** - Each subscribed channel gets a card showing:
  - Channel name and tone indicator
  - Topic and action item counts
  - Summary snippet (first 150 characters)
  - Last refresh timestamp
- **Click to View Details** - Cards navigate to full summary page
- **Dashboard Metrics** - Overview of subscribed channels, summaries, topics, and actions
- **Empty States** - Guided onboarding for first-time users

**User Flow:**
- First visit → Welcome screen → Go to Settings
- No subscriptions → Empty state → Subscribe to channels
- Active summaries → Card grid → Click card → Detail view

#### 2. ⚙️ Settings (`pages/2_⚙️_Settings.py`)
Centralized configuration hub:
- **API Configuration** - Enter and save Slack & Cohere credentials
- **Channel Subscriptions** - Multi-select channels with per-channel date ranges
- **Auto-Refresh Settings** - Enable scheduled summary generation (1-24 hour intervals)
- **Generate Summaries** - Manual summary generation for all subscribed channels
- **Import/Export** - Save and restore your settings as JSON

**Features:**
- Real-time credential validation
- Parallel summary generation (up to 3 channels simultaneously)
- Progress tracking with status indicators
- Settings persistence to SQLite database

#### 3. 📄 Summary Detail (`pages/3_📄_Summary_Detail.py`)
Full summary view (accessed by clicking dashboard cards):
- **AI Insights** - Automatic detection of urgent items, blockers, engagement issues
- **Full Summary** - Complete markdown-formatted conversation recap
- **Metrics Display** - Topics, actions, questions, tone analysis
- **Sidebar Breakdown** - Detailed lists of topics, action items, questions
- **Export Options** - Download as Markdown, JSON, CSV
- **Post to Slack** - Share summary back to the channel with Block Kit formatting

**Navigation:**
- Back to Dashboard button
- Summary data loaded from session state
- Export capabilities for all supported formats

#### 4. 📊 Analytics (`pages/1_📊_Analytics.py`)
Data visualization and insights:
- **Tone Trends** - Time series of conversation sentiment
- **Tone Distribution** - Pie chart of positive/neutral/negative conversations
- **Top Topics** - Bar chart of most discussed themes
- **Channel Activity** - Comparison of summary counts across channels
- **Action Items** - Summary of tasks and top contributors

**Charts use VibeBites color palette:**
- Positive: Caribbean Current (teal)
- Neutral: Gray
- Negative: Indigo Dye (dark blue)

## 🎨 Color Scheme

VibeBites uses a custom color palette for consistent, accessible design:

| Color Name | Hex | Usage |
|------------|-----|-------|
| **Jet** | `#353535` | Dark backgrounds, primary text |
| **Caribbean Current** | `#3c6e71` | Primary accent, buttons, links |
| **White** | `#ffffff` | Light backgrounds, text on dark |
| **Platinum** | `#d9d9d9` | Secondary backgrounds, borders |
| **Indigo Dye** | `#284b63` | Secondary accent, highlights |

All colors meet WCAG 2.1 AA or AAA accessibility standards.

## 📁 Project Structure

```
vibebites/
├── app.py                          # Main dashboard with summary cards
├── pages/
│   ├── 1_📊_Analytics.py          # Analytics and visualizations
│   ├── 2_⚙️_Settings.py           # Settings and configuration
│   └── 3_📄_Summary_Detail.py     # Full summary detail view
├── src/
│   ├── components/
│   │   ├── __init__.py
│   │   └── summary_card.py         # Reusable summary card component
│   ├── services/
│   │   ├── slack_fetcher.py        # Slack API integration
│   │   ├── summarizer.py           # Cohere AI summarization
│   │   ├── storage.py              # SQLite database operations
│   │   ├── scheduler.py            # Background job scheduling
│   │   └── analytics.py            # Analytics data processing
│   ├── utils/
│   │   ├── helpers.py              # Utility functions
│   │   ├── colors.py               # Color palette constants
│   │   ├── styling.py              # CSS styling utilities
│   │   └── settings_manager.py     # Settings management
│   └── styles/
│       └── custom.css              # Custom Streamlit styling
├── .streamlit/
│   └── config.toml                 # Streamlit theme configuration
├── data/
│   └── summaries.db                # SQLite database (auto-created)
├── docs/
│   ├── palette.txt                 # Color palette reference
│   ├── color-scheme.md             # Detailed color documentation
│   └── styling-guide.md            # Implementation guide
├── config.py                       # Application configuration
├── requirements.txt                # Python dependencies
└── README.md                       # This file
```

## 🗄️ Database Schema

### `summaries` Table
Stores generated channel summaries:
- `id` - Primary key
- `channel_id` - Slack channel ID
- `channel_name` - Display name
- `time_start`, `time_end` - Summary time range (Unix timestamps)
- `last_refresh_ts` - Last update time
- `topics` - JSON array of discussion topics
- `actions` - JSON array of action items
- `open_questions` - JSON array of unanswered questions
- `tone` - Sentiment (positive/neutral/negative/mixed)
- `markdown` - Full summary text
- `created_at` - Creation timestamp

### `user_settings` Table
Persists user preferences:
- `id` - Always 1 (single row)
- `subscribed_channels` - JSON array of channel subscriptions
- `auto_refresh_enabled` - Boolean flag
- `refresh_interval` - Hours between refreshes
- `created_at`, `updated_at` - Timestamps

## 🔧 Configuration

### Environment Variables (`.env`)
```env
COHERE_API_KEY=your_cohere_api_key
SLACK_BOT_TOKEN=xoxb-your-slack-bot-token
```

### Application Config (`config.py`)
- **AI Model**: `command-r7b-12-2024` (Cohere)
- **Temperature**: `0.3` (focused, deterministic)
- **Chunk Size**: `2000` tokens (for long conversations)
- **Max Messages**: `500` per fetch
- **Available Intervals**: 1h, 2h, 3h, 6h, 12h, 24h
- **Database Path**: `data/summaries.db`

## 🎯 Key Features Explained

### 1. Summary Cards (Masonry Layout)
- **Responsive Grid** - Automatically adjusts to 1-3 columns
- **Hover Effects** - Cards elevate with colored border on hover
- **Click Navigation** - Card click stores summary in session state and navigates
- **Gradient Backgrounds** - Jet color shades for depth
- **Tone Badges** - Color-coded sentiment indicators

### 2. Settings Management
- **Session State** - In-memory storage for current session
- **Database Persistence** - Settings saved to SQLite for next session
- **Import/Export** - JSON-based configuration backup/restore
- **Validation** - Real-time API credential checking

### 3. Auto-Refresh Scheduler
- **Background Jobs** - APScheduler-based task execution
- **Configurable Intervals** - 1-24 hours
- **Parallel Execution** - Up to 3 channels processed simultaneously
- **Job Management** - View active schedules, cancel all option

### 4. AI-Powered Insights
Automatic detection of:
- **Urgent Action Items** - Keywords: "urgent", "ASAP", "immediately"
- **Blockers** - Keywords: "blocked", "stuck", "waiting on"
- **Low Engagement** - Fewer than 3 topics identified
- **High Questions** - 5+ unanswered questions
- **Decision Points** - Keywords: "decided", "agreed", "approved"

### 5. Export Formats

**Markdown:**
```markdown
# Summary: #channel-name
**Date Range:** Jan 1, 2025 - Jan 2, 2025

## Key Topics
- Topic 1
- Topic 2

## Action Items
- [@user]: Do something
...
```

**JSON:**
```json
{
  "channel": "channel-name",
  "topics": [...],
  "actions": [...],
  "tone": "positive"
}
```

**CSV:**
```csv
Type,Content
Channel,channel-name
Topics,
,Topic 1
,Topic 2
...
```

## 🔄 User Workflows

### First-Time Setup
1. Open app → Welcome screen
2. Click "Go to Settings"
3. Enter API credentials → Save
4. Subscribe to channels → Save
5. Click "Generate Summaries Now"
6. Wait for processing → View results
7. Click "View Dashboard"

### Daily Usage
1. Open app → Dashboard loads automatically
2. View summary cards for subscribed channels
3. Click card → Full detail view
4. Export or share as needed
5. Check Analytics for trends

### Managing Subscriptions
1. Go to Settings
2. Multi-select channels
3. Set per-channel date ranges
4. Save subscriptions
5. Generate summaries
6. Return to dashboard

## 🎨 Customization

### Changing Colors
Edit `src/utils/colors.py`:
```python
COLORS = {
    'jet': '#353535',           # Change to your dark color
    'caribbean_current': '#3c6e71',  # Change to your primary accent
    ...
}
```

### Modifying Card Layout
Edit `src/components/summary_card.py`:
- Adjust `num_cols` in `render_summary_cards_grid()` for column count
- Modify HTML styling in `render_summary_card()`

### Custom CSS
Edit `src/styles/custom.css` or use inline styles via:
```python
from utils.styling import inject_custom_css
inject_custom_css("path/to/your.css")
```

## 📊 Analytics Explained

### Tone Trend Analysis
- Tracks positive/neutral/negative counts over time
- Helps identify sentiment patterns
- Useful for team morale monitoring

### Topic Frequency
- Identifies most discussed themes
- Reveals focus areas and priorities
- Helps discover emerging topics

### Channel Activity
- Compares summary counts across channels
- Highlights active vs. quiet channels
- Informs resource allocation

### Action Item Tracking
- Monitors task generation rate
- Identifies top contributors
- Ensures accountability

## 🐛 Troubleshooting

### "Slack token not configured"
- Go to Settings → Enter valid Slack Bot Token (starts with `xoxb-`)

### "No messages found"
- Channel may be empty for selected date range
- Try different date range or channel

### Summaries not appearing on dashboard
- Ensure channels are subscribed in Settings
- Generate summaries via Settings page
- Refresh dashboard

### Auto-refresh not working
- Enable in Settings
- Check that scheduler is initialized
- Verify channels are subscribed

### Export/Post to Slack fails
- Verify API credentials
- Check Slack app has `chat:write` scope
- Ensure network connectivity

## 🚀 Deployment

### Local Development
```bash
streamlit run app.py
```

### Production (Streamlit Cloud)
1. Push to GitHub repository
2. Connect repo to [Streamlit Cloud](https://streamlit.io/cloud)
3. Add secrets in Streamlit Cloud dashboard:
   - `SLACK_BOT_TOKEN`
   - `COHERE_API_KEY`
4. Deploy

### Docker Deployment
```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 8501
CMD ["streamlit", "run", "app.py"]
```

## 🤝 Contributing

Contributions welcome! Areas for enhancement:
- Additional chart types in Analytics
- More AI insight detection patterns
- User authentication and multi-user support
- Webhook integration for real-time updates
- Slack slash command interface
- Email digest notifications

## 📄 License

See LICENSE file for details.

## 🙏 Acknowledgments

- **Streamlit** - Web framework
- **Cohere** - AI summarization
- **Slack API** - Workspace integration
- **Plotly** - Interactive charts
- **APScheduler** - Background jobs

## 📞 Support

For issues, questions, or feature requests:
- Check troubleshooting section
- Review documentation in `docs/`
- Check existing GitHub issues
- Create new issue with details

---

Built with ❤️ using Streamlit, Cohere, and Slack API

**Happy Summarizing! 🎵**
