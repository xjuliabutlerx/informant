# Informant — AI-Powered Morning News Brief

[![GitHub](https://img.shields.io/badge/GitHub-informant-181717?logo=github)](https://github.com/xjuliabutlerx/informant)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Claude](https://img.shields.io/badge/Powered_by-Claude-CC785C?logo=anthropic&logoColor=white)](https://www.anthropic.com/)

Informant fetches the latest news for topics you care about, summarises them with Claude, and delivers a clean HTML email to your inbox every morning.

---

## How it works

1. `fetch_news.py` pulls the top articles for each configured topic from **NewsAPI**
2. `generate_brief.py` sends those articles to **Claude** (claude-opus-4-6) which writes a polished HTML email
3. `send_email.py` delivers the email via **Gmail SMTP** using an App Password
4. `main.py` ties it all together; a `--dry-run` flag lets you preview locally

---

## Setup

### 1. Clone the project

```bash
git clone <your-repo-url>
cd informant
```

### 2. Create your `.env` file

```bash
cp .env.example .env
```

Open `.env` and fill in the four values (see sections below for how to obtain each one).

### 3. Get a NewsAPI key

1. Go to <https://newsapi.org/register> and create a free account
2. Copy your API key from the dashboard
3. Paste it into `.env` as `NEWS_API_KEY`

> **Note:** The free plan allows up to 100 requests/day and returns articles up to a month old — plenty for a daily brief.

### 4. Get an Anthropic API key

1. Sign in at <https://console.anthropic.com/>
2. Navigate to **API Keys** → **Create Key**
3. Copy the key and paste it into `.env` as `ANTHROPIC_API_KEY`

### 5. Generate a Gmail App Password

App Passwords let Informant send email on your behalf without using your real Gmail password. You need **2-Step Verification** enabled on your Google account first.

1. Go to your Google Account → **Security** → **2-Step Verification** (enable it if not already on)
2. Return to **Security** and search for **"App passwords"** (or go to <https://myaccount.google.com/apppasswords>)
3. Under **Select app**, choose **Mail**; under **Select device**, choose **Mac** (or "Other")
4. Click **Generate** — Google will show a 16-character password
5. Paste it (without spaces) into `.env` as `GMAIL_APP_PASSWORD`
6. Set `GMAIL_ADDRESS` to the Gmail address you just used

### 6. Configure your topics

Edit `config.json` to customise:

| Key | Description | Example |
|-----|-------------|---------|
| `topics` | List of news topics to fetch | `["AI", "climate", "finance"]` |
| `recipient_email` | Where to send the brief | `"you@example.com"` |
| `articles_per_topic` | How many articles per topic | `3` |
| `email_subject` | Subject line of the email | `"Your Morning Brief"` |

### 7. Install dependencies

```bash
pip install -r requirements.txt
```

---

## Running Informant

### Dry run (preview in terminal — no email sent)

```bash
python main.py --dry-run
```

### Send the email

```bash
python main.py
```

---

## Scheduling with launchd on macOS

launchd is the macOS job scheduler (like cron, but better integrated with the OS). The included `com.morningbrief.plist` file configures Informant to run every day at **7:00 AM**.

### Step 1 — Edit the plist

Open `com.morningbrief.plist` and replace the two placeholder paths:

```xml
<!-- Replace with the output of: which python3 -->
<string>/usr/local/bin/python3</string>

<!-- Replace with the absolute path to your main.py -->
<string>/Users/YOUR_USERNAME/Documents/Coding/informant/main.py</string>
```

Also update the `WorkingDirectory` key:

```xml
<string>/Users/YOUR_USERNAME/Documents/Coding/informant</string>
```

To find the correct Python path, run:

```bash
which python3
```

### Step 2 — Install the plist

Copy it to the LaunchAgents folder and load it:

```bash
cp com.morningbrief.plist ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/com.morningbrief.plist
```

### Step 3 — Verify it's loaded

```bash
launchctl list | grep morningbrief
```

You should see a line with `com.morningbrief`.

### Useful launchd commands

| Action | Command |
|--------|---------|
| Run immediately (test) | `launchctl start com.morningbrief` |
| Stop the job | `launchctl stop com.morningbrief` |
| Unload (disable) | `launchctl unload ~/Library/LaunchAgents/com.morningbrief.plist` |
| View logs | `cat /tmp/morningbrief.log` |
| View errors | `cat /tmp/morningbrief.error.log` |

> **Tip:** Your Mac must be awake at 7:00 AM for the job to fire. If it's asleep, launchd will run it the next time the Mac wakes if you add `<key>StartOnMount</key><true/>` to the plist — though for a news brief, waiting until the next scheduled day is usually fine.

---

## Project structure

```
informant/
├── main.py              # Entry point (--dry-run flag)
├── fetch_news.py        # NewsAPI integration
├── generate_brief.py    # Claude summarisation
├── send_email.py        # Gmail SMTP delivery
├── config.json          # Topics, recipient, settings
├── .env                 # Secrets (never commit this)
├── .env.example         # Template for .env
├── requirements.txt     # Python dependencies
├── com.morningbrief.plist  # macOS launchd schedule
└── README.md
```

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `NEWS_API_KEY` error | Check the key in `.env` and that your NewsAPI account is active |
| `ANTHROPIC_API_KEY` error | Verify the key in `.env` and that you have API credits |
| Gmail authentication error | Re-generate the App Password; ensure 2-Step Verification is on |
| No articles returned | Try broader topic keywords in `config.json` |
| launchd job not firing | Run `launchctl list \| grep morningbrief`; check `/tmp/morningbrief.error.log` |
