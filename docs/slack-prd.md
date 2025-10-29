# 🤓 Product Requirements Document (PRD)

## Project: **Slack Summary Streamer (Cohere + LangChain Slack Toolkit)**

**Version:** 1.0
**Date:** October 2025
**Team:** Team Caffeine Ate d

---

## 1️⃣ Overview

Build a **Streamlit web app** that connects to Slack, fetches public-channel messages, and generates **AI-powered summaries and recaps** using **Cohere + LangChain**.

Summaries:

* Default to **previous day**
* Can be customized by duration (Today, Yesterday, Last 7 Days, Custom)
* **Auto-refresh periodically** throughout the day

Goal: provide real-time, lightweight insight into Slack discussions — turning daily noise into clarity.

---

## 2️⃣ Problem Statement

Slack moves fast; important context disappears in chat threads. Teams waste time catching up, while managers lack visibility into ongoing topics, tone, or morale.
Manual recaps are inconsistent and costly. There’s no simple, automated way to **summarize Slack conversations in real time**.

**Slack Summary Streamer** fixes that — it continuously summarizes channel discussions, providing a live “what’s happening” feed for any public channel.

---

## 3️⃣ Objectives & Success Metrics

| Objective                               | Success Metric               |
| --------------------------------------- | ---------------------------- |
| Generate clear, human-quality summaries | 90% relevance in internal QA |
| Support auto-updates                    | Refreshes every 1–3 hours    |
| Summarize configurable durations        | Default = previous day       |
| Multi-channel support                   | Handle 3–5 channels at once  |
| Lightweight deployment                  | Streamlit web app            |
| Cohere + LangChain integration          | LLM summaries via Cohere     |

---

## 4️⃣ Core Features

### 🧩 **Slack Integration**

* Fetch messages via **LangChain Slack Toolkit**
* Supports **public channels only** (MVP)
* Incremental fetch using timestamp (since last summary)
* Store minimal metadata (user, text, ts)

### 🧠 **Summarization Engine (Cohere)**

* Built with **LangChain (Cohere integration)**
* Map-Reduce summarization:

  * Map: summarize chunks of messages
  * Reduce: merge summaries into final recap
* Output:

  * Topics
  * Action items
  * Open questions
  * Tone summary
  * Markdown-formatted recap

### 🔁 **Auto-Update Scheduler**

* Refresh summaries every 3 hours by default
* Configurable via UI (e.g., 1h, 2h, 3h)
* Runs background job with **APScheduler**

### 🕢 **Date Range Support**

* Dropdown: Today / Yesterday / Last 7 Days / Custom
* Default = Yesterday

### 🖥️ **Streamlit Dashboard**

* Channel selector
* Date range picker
* Summary cards (topics, tone, actions, last update time)
* Buttons:

  * **Force Refresh**
  * **Export Summary (Markdown/PDF)**
  * **Post to Slack (optional)**

---

## 5️⃣ Architecture

```
Streamlit UI
   │
   ├── Channel & Range Picker
   │
   ├── LangChain Slack Toolkit
   │     └── conversations.history → messages
   │
   ├── Chunker & Cleaner
   │
   ├── LangChain + Cohere Summarization Chain
   │     ├── Map: ChatCohere on chunks
   │     └── Reduce: Aggregate into final recap
   │
   ├── Storage (SQLite / JSON)
   │
   └── APScheduler → Periodic refresh jobs
```

---

## 6️⃣ Tech Stack

| Component             | Tool                          |
| --------------------- | ----------------------------- |
| **Frontend**          | Streamlit                     |
| **LLM**               | Cohere via `langchain-cohere` |
| **Agent Framework**   | LangChain                     |
| **Slack Integration** | LangChain Slack Toolkit       |
| **Scheduler**         | APScheduler                   |
| **Storage**           | SQLite or JSON                |
| **Language**          | Python 3.10+                  |

---

## 7️⃣ Example Prompts

**Map Prompt (Chunk Summary)**

```
You are a Slack recap assistant. Summarize this chat slice in 3–5 bullet points.  
Include: main topics, decisions/actions, open questions, and tone.  
Return only markdown bullets.
```

**Reduce Prompt (Daily Recap)**

```
Combine the chunk summaries into a single recap.
Output:
1. Top topics
2. Key decisions/actions (with owners if obvious)
3. Open questions
4. Overall tone
Return as markdown plus JSON block:
{"topics":[],"actions":[],"open_questions":[],"tone":""}
```

---

## 8️⃣ Data Schema

```json
{
  "channel_id": "C0123",
  "channel_name": "general",
  "time_start": 1730130600,
  "time_end": 1730216999,
  "last_refresh_ts": 1730180001,
  "topics": ["feature release", "bug fixes"],
  "actions": [{"text": "Deploy v2.0 Friday", "owner": "U01"}],
  "open_questions": ["Who will handle QA?"],
  "tone": "positive",
  "markdown": "## Recap: ...",
  "last_seen_ts": "1730180001"
}
```

---

## 9️⃣ Scheduler Configuration

| Parameter              | Default | Description          |
| ---------------------- | ------- | -------------------- |
| `REFRESH_INTERVAL_MIN` | 180     | Auto-update every 3h |
| `TZ`                   | Local   | Workspace timezone   |
| `COHERE_API_KEY`       | —       | Required             |
| `SLACK_BOT_TOKEN`      | —       | Required             |

---

## 🔟 MVP Flow (User Journey)

1. User opens Streamlit app
2. Enters **Slack Bot Token**
3. Selects **channel(s)** + **date range**
4. App fetches messages → Cohere summarizes
5. Displays markdown summary + JSON metadata
6. Summary **auto-refreshes** every few hours
7. Optional: user exports or posts summary to Slack

---

## 🗳️ Risks & Mitigations

| Risk                | Mitigation                              |
| ------------------- | --------------------------------------- |
| Slack rate limits   | Cache & incremental fetch               |
| API errors          | Retry logic, graceful fallbacks         |
| Token expiry        | Re-auth prompt                          |
| LLM latency/cost    | Smaller chunks, cohere “command-light”  |
| JSON parse failures | Pydantic validation + fallback markdown |

---

## 📊 Future Enhancements

* Thread summarization
* Private channel access
* Sentiment analytics dashboard
* Slack “/summary” command
* Email digest (daily recap push)
* Semantic search: “What did we decide about Project X?”

---

## ✅ MVP Deliverables

* Working **Streamlit dashboard**
* Cohere-powered summarizer
* Slack fetch & recap (default: yesterday)
* Auto-refresh (3h intervals)
* JSON + Markdown outputs
* Optional “Post to Slack” feature

---

## 🗓️ Development Timeline (Hackathon Day)

| Time        | Task                                           |
| ----------- | ---------------------------------------------- |
| 08:30–09:30 | Slack app setup + Cohere API key config        |
| 09:30–12:00 | Slack fetch + summarization pipeline           |
| 12:00–14:00 | Streamlit UI (channel picker, summary display) |
| 14:00–15:30 | Scheduler + caching                            |
| 15:30–16:30 | Testing + fallback handling                    |
| 16:30–17:00 | Final demo polish                              |
| 17:15       | Present                                        |