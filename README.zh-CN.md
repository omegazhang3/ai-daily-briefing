# ai-daily-briefing

[English](README.md) | [中文](README.zh-CN.md)

每日 AI 信息早报 — 6 个信源采集，4 个维度输出，互相补盲。Web 界面 + 命令行 + SQLite 存储。

## 信源

| 信源 | 类型 | 语言 | 定位 |
|---|---|---|---|
| [The Verge AI](https://www.theverge.com/rss/ai-artificial-intelligence/index.xml) | RSS | 英文 | 主流 AI 产品和行业动态 |
| [TechCrunch AI](https://techcrunch.com/category/artificial-intelligence/feed/) | RSS | 英文 | 创业公司和融资消息 |
| [Hacker News](https://hn.algolia.com/api/) | API | 英文 | 社区真实讨论度，开源项目 |
| [量子位](https://www.qbitai.com/) | HTML | 中文 | 中文 AI 资讯主力源 |
| [arXiv cs.AI](https://arxiv.org/list/cs.AI/recent) | API | 英文 | 最新论文标题和摘要 |
| [BestBlogs.dev](https://www.bestblogs.dev/feeds/rss) | RSS | 中文 | 中文技术博客 |

## 简报板块

1. 🔬 **今天值得关注的新模型 / 新工具**
2. 📦 **GitHub 上比较有意思的项目**
3. 🔥 **X 上讨论度比较高的 AI 动态**
4. 📚 **值得后续单独研究的文章或教程**

## 信源互补逻辑

```
英文媒体 (The Verge + TechCrunch)  → 行业动态、产品发布
社区热度 (Hacker News)             → 开源项目、技术讨论
中文媒体 (量子位 + BestBlogs)      → 国内 AI 生态
论文 (arXiv)                       → 前沿研究方向
```

## 功能特性

- **Web 界面** — 深色主题，一键采集，按日期/分类浏览
- **命令行** — 终端直接运行，输出 Markdown
- **SQLite** — 自动去重，历史查询，趋势分析
- **6 个信源** — 英文媒体 + 中文媒体 + 社区 + 论文
- **定时推送** — 通过 Hermes Agent 每天推送到 Telegram

## 安装

```bash
cd ai-daily-briefing
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # 编辑 .env 配置
```

## 配置 (.env)

```bash
DELIVERY_TARGET=telegram:omega34  # 推送目标
CRON_SCHEDULE=0 23 * * *          # 推送时间 (UTC)
MAX_ITEMS_PER_SOURCE=10            # 每源最大条数
HOURS_LOOKBACK=28                  # 回溯小时数
WEB_PORT=8066                      # Web 服务端口
```

## 运行

### Web 界面

```bash
source venv/bin/activate
python web_server.py
# 打开 http://localhost:8066
```

- 点击「收集信息」按钮抓取最新数据
- 按分类浏览，按日期切换
- 数据自动保存到 SQLite

### 命令行

```bash
source venv/bin/activate
python ai_daily_briefing.py
# 输出: output/briefing_YYYYMMDD.md
```

### 查询数据库

```python
from db import query_articles, get_stats, get_dates

# 按日期/来源/分类查询
articles = query_articles(date="2026-06-16", source="量子位")

# 统计
stats = get_stats()
# → {'total': 55, 'by_source': {...}, 'by_lang': {...}}

# 历史日期
get_dates()
# → ['2026-06-16', '2026-06-15', ...]
```

## 许可证

MIT
