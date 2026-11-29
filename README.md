# AI Daily Digest

[![Tests](https://github.com/Hieu3945/ai-daily-digest/actions/workflows/tests.yml/badge.svg)](https://github.com/Hieu3945/ai-daily-digest/actions/workflows/tests.yml)
[![Daily digest](https://github.com/Hieu3945/ai-daily-digest/actions/workflows/daily.yml/badge.svg)](https://github.com/Hieu3945/ai-daily-digest/actions/workflows/daily.yml)

Every morning at 08:00, this pipeline reads news from RSS feeds, lets an LLM summarise and
score each article, saves everything to Google Sheets and sends the top stories to
Telegram. It runs for free on GitHub Actions - no server needed.

**Demo:** _screenshots of a real Telegram message and Google Sheet coming soon_

<!-- Replace with real screenshots:
![Telegram digest](assets/telegram.png)
![Google Sheet](assets/sheet.png)
-->

## The problem

Small teams want to follow news about their industry and competitors, but nobody has time
to read dozens of sites every day. This pipeline reads them for you and sends a short,
ranked digest to the chat app the team already uses, while keeping a searchable history
in a spreadsheet.

## How it works

```text
RSS feeds ──> collect ──> skip links already in the sheet ──> Gemini (batches of 10, JSON)
                                                                   │
              Telegram <── top 5 message <── Google Sheets <── validated + sorted results
```

1. **Collect** - read the newest articles from the feeds in `config.yaml` (`feedparser`)
2. **De-duplicate** - drop links that are already in the Google Sheet, so old news is
   never analyzed or sent twice
3. **Analyze** - send articles to Gemini in batches of 10; get back JSON with a 2-sentence
   summary, a category and a relevance score (1-5). Every answer is validated, failed calls
   are retried, and a batch that still fails is skipped instead of stopping the run
4. **Store** - append one row per article to Google Sheets (`gspread`)
5. **Deliver** - send the 5 most relevant articles to a Telegram chat
6. **Schedule** - GitHub Actions runs `main.py` every day at 01:00 UTC (08:00 Vietnam time)

## Project structure

```text
ai-daily-digest/
├── main.py                       # runs the whole pipeline: collect -> analyze -> deliver
├── src/
│   ├── llm.py                    # ask_llm(): the only place that talks to Gemini
│   ├── collect.py                # read RSS/Atom feeds listed in config.yaml
│   ├── analyze.py                # batched LLM analysis as validated JSON
│   └── deliver.py                # Google Sheets (with de-duplication) + Telegram
├── tests/                        # pytest tests, no network or API key needed
├── config.yaml                   # feeds, topic and digest size - edit without touching code
├── .github/workflows/daily.yml   # daily schedule + "Run workflow" button
├── .github/workflows/tests.yml   # lint + tests on every push (Python 3.10 and 3.12)
├── requirements.txt
└── .env.example
```

## Configuration

Everything a client usually wants to change lives in `config.yaml`:

```yaml
topic: "AI tools and automation for small businesses"
limit_per_feed: 10   # newest articles read from each feed
top_n: 5             # articles sent to Telegram
feeds:
  - name: Hacker News
    url: https://hnrss.org/frontpage
```

Change the topic and the feeds, commit, and the next run follows the new settings.

## Setup

You need four free accounts: Google AI Studio, Telegram, Google Cloud and GitHub.
No credit card is required.

### 1. Gemini API key

1. Open [Google AI Studio](https://aistudio.google.com), sign in and click **Get API key**.
2. Copy the key. This is `GEMINI_API_KEY`.
3. Optional: the default model is `gemini-3.1-flash-lite`. Model names change often, so if
   it is no longer listed in AI Studio, set `GEMINI_MODEL` to a current one.

The free tier is enough for one digest a day. Data sent on the free tier may be used by
Google to improve its products, so only send public news.

### 2. Telegram bot

1. In Telegram, open a chat with **@BotFather**, send `/newbot` and follow the questions.
   BotFather replies with a token like `123456:ABC...`. This is `TELEGRAM_TOKEN`.
2. Open a chat with your new bot and send it any message (bots cannot message you first).
3. Open `https://api.telegram.org/bot<TELEGRAM_TOKEN>/getUpdates` in a browser and find
   `"chat":{"id":...}`. That number is `TELEGRAM_CHAT_ID`.
   For a group: add the bot to the group, send a message there, and use the group id
   (it starts with `-`).

### 3. Google Sheets service account

1. In the [Google Cloud Console](https://console.cloud.google.com), create a project.
2. Go to **APIs & Services -> Library**, search for **Google Sheets API** and enable it.
3. Go to **IAM & Admin -> Service accounts -> Create service account** (no roles needed).
4. Open the new account, go to **Keys -> Add key -> Create new key -> JSON**. A `.json`
   file is downloaded. Its content is `GOOGLE_CREDENTIALS`. Keep the file outside this
   repository and never commit it.
5. Create an empty Google Sheet and **share** it with the `client_email` from the JSON
   file, as **Editor**.
6. Copy the sheet id from its URL: `https://docs.google.com/spreadsheets/d/<SHEET_ID>/edit`.

The header row is written automatically on the first run.

### 4. GitHub secrets

In the repository, go to **Settings -> Secrets and variables -> Actions** and add these
**repository secrets**:

| Secret | Value |
| --- | --- |
| `GEMINI_API_KEY` | key from Google AI Studio |
| `TELEGRAM_TOKEN` | token from @BotFather |
| `TELEGRAM_CHAT_ID` | chat id from `getUpdates` |
| `GOOGLE_CREDENTIALS` | the whole content of the service account `.json` file |
| `SHEET_ID` | id from the Google Sheet URL |

Optional: on the **Variables** tab, add `GEMINI_MODEL` to change the model.

### 5. First run

1. Open the **Actions** tab, choose **Daily digest** and click **Run workflow**.
2. Tick **Dry run** the first time: the message is printed in the job log, nothing is
   saved or sent, and only `GEMINI_API_KEY` is used.
3. Run it again without dry run. You should get a Telegram message and new rows in the
   sheet. From now on it runs by itself every morning.

If a run fails, GitHub marks it red and emails you; the log shows a short reason, such as
`Setup problem: SHEET_ID is not set`.

## Run locally

```bash
git clone https://github.com/Hieu3945/ai-daily-digest.git
cd ai-daily-digest
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env             # Windows: copy .env.example .env - then add your keys
python -m pytest -q
```

Each step can also be run on its own:

```bash
python -m src.collect        # print what would be collected today (no key needed)
python -m src.analyze        # collect + analyze, print the top stories (needs GEMINI_API_KEY)
python main.py --dry-run     # whole pipeline, print the Telegram message (needs GEMINI_API_KEY)
python main.py               # full run: also needs the Google Sheets and Telegram settings
```

Locally, `GOOGLE_CREDENTIALS` can be a path to the `.json` file instead of its content.

## Tech stack

Python 3.10+, Gemini API (`google-genai`), feedparser, gspread, Telegram Bot API,
GitHub Actions, pytest, ruff

## Limitations and next steps

- **Timing:** GitHub's scheduled runs can start several minutes late, and GitHub disables
  the schedule of a public repository after 60 days without commits (re-enable it in the
  Actions tab, or move the job to a small server with cron).
- **RSS only:** sites without a feed are not covered. Scraping them would need per-site
  code and a check of each site's terms.
- **Feed text only:** the LLM sees the title and the feed summary, not the full article,
  so summaries of short feed entries can be thin.
- **Relevance is the LLM's judgement:** scores can vary from day to day. A next step is to
  collect feedback (for example a "useful?" column in the sheet) and adjust the prompt.
- **Free tier limits:** a very long feed list can hit Gemini's daily quota; the pipeline
  then skips the failed batches and sends what it has.
- **Next steps:** a weekly summary, several topics for several chats, and an email channel.
