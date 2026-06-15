# ai-daily-briefing

[English](README.md) | [中文](README.zh-CN.md)

每日 AI 信息早报 — 6 个信源采集，4 个维度输出，互相补盲。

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

四个维度互相补盲，避免单一信源的信息茧房。

## 安装

```bash
cd ai-daily-briefing
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # 编辑 .env 配置
```

## 配置 (.env)

所有可配置项在 `.env` 文件中：

```bash
# 推送目标 (Hermes Agent delivery target)
DELIVERY_TARGET=telegram:omega34

# 推送时间 (UTC cron 格式)
# 北京时间 07:00 = UTC 23:00
CRON_SCHEDULE=0 23 * * *

# 每个源最大条数
MAX_ITEMS_PER_SOURCE=10

# 回溯小时数 (抓取最近 N 小时的内容)
HOURS_LOOKBACK=28
```

修改推送目标或时间只需编辑 `.env`，不用改代码。

## 运行

```bash
source venv/bin/activate
python ai_daily_briefing.py
```

输出保存到 `output/briefing_YYYYMMDD.md`。

## 许可证

MIT
