# ai-daily-briefing

[English](README.md) | [中文](README.zh-CN.md)

Daily AI news briefing aggregated from 6 sources across 4 dimensions.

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

## Install

```bash
cd ai-daily-briefing
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # Edit .env as needed
```

## Configuration (.env)

All configurable values are in `.env`:

```bash
# Delivery target (Hermes Agent)
DELIVERY_TARGET=telegram:omega34

# Push time (UTC cron format)
# Beijing 07:00 = UTC 23:00
CRON_SCHEDULE=0 23 * * *

# Max items per source
MAX_ITEMS_PER_SOURCE=10

# Lookback hours
HOURS_LOOKBACK=28
```

## Run

```bash
source venv/bin/activate
python ai_daily_briefing.py
```

Output saved to `output/briefing_YYYYMMDD.md`.

## License

MIT
