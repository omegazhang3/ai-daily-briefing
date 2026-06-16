# ai-daily-briefing

[English](README.md) | [中文](README.zh-CN.md)

Daily AI news briefing aggregated from 6 sources across 4 dimensions. Web UI + CLI + SQLite storage.

## Sources

| Source | Type | Language | Focus |
|---|---|---|---|
| [The Verge AI](https://www.theverge.com/rss/ai-artificial-intelligence/index.xml) | RSS | EN | Mainstream AI products & industry |
| [TechCrunch AI](https://techcrunch.com/category/artificial-intelligence/feed/) | RSS | EN | Startups & funding |
| [Hacker News](https://hn.algolia.com/api/) | API | EN | Community discussion & open source |
| [量子位](https://www.qbitai.com/) | HTML | ZH | Chinese AI news |
| [arXiv cs.AI](https://arxiv.org/list/cs.AI/recent) | API | EN | Latest research papers |
| [BestBlogs.dev](https://www.bestblogs.dev/feeds/rss) | RSS | ZH | Chinese tech blogs |

## Output Categories

1. 🔬 New models / tools worth watching
2. 📦 Interesting GitHub projects
3. 🔥 Hot community discussions
4. 📚 Articles worth deeper research

## Features

- **Web UI** — Dark-themed dashboard with one-click data collection
- **CLI** — Run from terminal, output to markdown
- **SQLite** — Auto-dedup, historical queries, trend analysis
- **6 Sources** — English media + Chinese media + community + papers
- **Cron** — Daily push to Telegram via Hermes Agent

## Install

```bash
cd ai-daily-briefing
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # Edit .env as needed
```

## Configuration (.env)

```bash
DELIVERY_TARGET=telegram:omega34  # Push target
CRON_SCHEDULE=0 23 * * *          # Push time (UTC)
MAX_ITEMS_PER_SOURCE=10            # Max items per source
HOURS_LOOKBACK=28                  # Lookback hours
WEB_PORT=8066                      # Web server port
```

## Run

### Web UI

```bash
source venv/bin/activate
python web_server.py
# Open http://localhost:8066
```

- Click "收集信息" to fetch latest data
- View by category, filter by date
- Data auto-saved to SQLite

### CLI

```bash
source venv/bin/activate
python ai_daily_briefing.py
# Output: output/briefing_YYYYMMDD.md
```

### Query Database

```python
from db import query_articles, get_stats, get_dates

# Query by date/source/category
articles = query_articles(date="2026-06-16", source="量子位")

# Stats
stats = get_stats()
# → {'total': 55, 'by_source': {...}, 'by_lang': {...}}

# Historical dates
get_dates()
# → ['2026-06-16', '2026-06-15', ...]
```

## License

MIT
