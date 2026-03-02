# Informant — AI-Powered News Brief

[![GitHub](https://img.shields.io/badge/GitHub-informant-181717?logo=github)](https://github.com/xjuliabutlerx/informant)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Claude](https://img.shields.io/badge/Powered_by-Claude-CC785C?logo=anthropic&logoColor=white)](https://www.anthropic.com/)

Informant fetches the latest news for topics and stock tickers you care about, summarises everything with Claude, and delivers a clean HTML email to your inbox on a schedule you define.

---

## How it works

1. `fetch_news.py` pulls the top articles for each configured topic and ticker from **NewsAPI**
2. `generate_brief.py` sends those articles to **Claude** (`claude-opus-4-6`) which writes a polished HTML email
3. `send_email.py` delivers the email via **Gmail SMTP** using an App Password
4. `main.py` ties it all together; `--dry-run` lets you preview the HTML without sending

---

## Setup

### 1. Clone the repo

```bash
git clone https://github.com/xjuliabutlerx/informant.git
cd informant
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Create your `.env` file

```bash
cp .env.example .env
```

Open `.env` and fill in the four values described below.

#### Get a NewsAPI key

1. Go to <https://newsapi.org/register> and create a free account
2. Copy your API key from the dashboard
3. Paste it into `.env` as `NEWS_API_KEY`

> **Note:** The free plan allows up to 100 requests/day — plenty for a daily brief.

#### Get an Anthropic API key

1. Sign in at <https://console.anthropic.com/>
2. Navigate to **API Keys** → **Create Key**
3. Paste it into `.env` as `ANTHROPIC_API_KEY`

#### Generate a Gmail App Password

App Passwords let Informant send email on your behalf without using your real Gmail password. Requires **2-Step Verification** to be enabled first.

1. Go to <https://myaccount.google.com/apppasswords>
2. Under **Select app**, choose **Mail**; under **Select device**, choose **Mac** (or "Other")
3. Click **Generate** — copy the 16-character password
4. Paste it (without spaces) into `.env` as `GMAIL_APP_PASSWORD`
5. Set `GMAIL_ADDRESS` to the Gmail address you just used

### 4. Configure `config.json`

Copy the example and edit it to match your preferences:

```bash
cp config-example.json config.json
```

#### Top-level fields

| Key | Description |
|-----|-------------|
| `recipient_email` | Where to deliver the briefs |
| `sender_name` | Display name shown in the From field (e.g. `"Informant"`) |
| `articles_per_topic` | How many articles to fetch per topic |
| `preferred_sources` | NewsAPI source IDs to prefer (falls back to all sources if no results) |

#### Groups

Informant supports multiple email groups — each with its own topics, schedule, and optional stock tickers. Define them under the `groups` key:

```json
{
  "recipient_email": "you@example.com",
  "sender_name": "Informant",
  "articles_per_topic": 5,
  "preferred_sources": ["bbc-news", "the-wall-street-journal", "the-new-york-times"],
  "groups": {
    "morning": {
      "topics": ["Topic One", "Topic Two"],
      "email_subject": "Your Morning Brief",
      "send_time": "07:00",
      "weekdays_only": false
    },
    "afternoon": {
      "topics": ["Stocks and Markets"],
      "tickers": ["AAPL", "MSFT"],
      "articles_per_ticker": 2,
      "email_subject": "Market Close Brief",
      "send_time": "18:00",
      "weekdays_only": true
    }
  }
}
```

#### Group fields

| Key | Description |
|-----|-------------|
| `topics` | List of news topics to fetch and summarise |
| `email_subject` | Subject line of the email |
| `send_time` | Time to send in `HH:MM` 24-hour format |
| `weekdays_only` | `true` to send Mon–Fri only; `false` for every day |
| `tickers` | *(optional)* List of stock ticker symbols to include |
| `articles_per_ticker` | *(optional)* How many articles to fetch per ticker |

---

## Running Informant

### Preview in terminal (no email sent)

```bash
python main.py --dry-run
```

By default this runs the `morning` group. Use `--group` to target another:

```bash
python main.py --group afternoon --dry-run
```

### Send an email immediately

```bash
python main.py --group morning
python main.py --group afternoon
```

---

## Scheduling with launchd (macOS)

Informant can install itself as a launchd job for each group that has a `send_time` configured.

### Install all schedules

```bash
python main.py --install
```

This reads `send_time` and `weekdays_only` from every group in `config.json` and writes + loads the corresponding plists into `~/Library/LaunchAgents/`. Jobs are named `com.informant.<group>`.

Re-run `--install` any time you change a schedule in `config.json` — it unloads and rewrites the affected plists automatically.

### Verify the jobs are loaded

```bash
launchctl list | grep informant
```

### Useful launchd commands

| Action | Command |
|--------|---------|
| Run a group immediately | `launchctl start com.informant.morning` |
| Stop a running job | `launchctl stop com.informant.morning` |
| Unload (disable) a job | `launchctl unload ~/Library/LaunchAgents/com.informant.morning.plist` |
| View stdout log | `cat /tmp/com.informant.morning.log` |
| View error log | `cat /tmp/com.informant.morning.error.log` |

> **Tip:** Your Mac must be awake at the scheduled time for the job to fire. If it's asleep, the job will run the next time the Mac wakes at or after the scheduled time.

---

## Project structure

```
informant/
├── main.py              # Entry point (--group, --dry-run, --install, --config)
├── fetch_news.py        # NewsAPI integration (topics + tickers, source fallback)
├── generate_brief.py    # Claude summarisation → HTML email
├── send_email.py        # Gmail SMTP delivery
├── config.json          # Your settings (gitignored — never commit this)
├── config-example.json  # Template to copy from
├── .env                 # Secrets (gitignored — never commit this)
├── .env.example         # Template to copy from
├── requirements.txt     # Python dependencies
└── README.md
```

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `NEWS_API_KEY` error | Check the key in `.env` and that your NewsAPI account is active |
| `ANTHROPIC_API_KEY` error | Verify the key in `.env` and that you have API credits |
| Gmail authentication error | Re-generate the App Password; ensure 2-Step Verification is on |
| No articles returned for a topic | Try broader keywords in `config.json` |
| No articles returned for a ticker | The ticker may not be in `_TICKER_QUERIES` in `fetch_news.py`; add a descriptive query for it |
| launchd job not firing | Run `launchctl list \| grep informant`; check the error log at `/tmp/com.informant.<group>.error.log` |
| Email cuts off mid-content | Increase `max_tokens` in `generate_brief.py` (currently 16 000) |
