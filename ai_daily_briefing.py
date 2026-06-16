#!/usr/bin/env python3
"""
AI Daily Briefing — 每日 AI 信息早报
从 6 个信源采集，按 4 个维度输出简报
"""

import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from html import unescape
from pathlib import Path

import feedparser
import requests
from bs4 import BeautifulSoup

# ===== 加载 .env =====
def load_env():
    env_file = Path(__file__).parent / ".env"
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())

load_env()

# ===== 配置 =====
MAX_ITEMS_PER_SOURCE = int(os.environ.get("MAX_ITEMS_PER_SOURCE", "10"))
HOURS_LOOKBACK = int(os.environ.get("HOURS_LOOKBACK", "28"))

# 时区
CST = timezone(timedelta(hours=8))
NOW = datetime.now(CST)


# ===== 工具函数 =====
def clean_html(text):
    """清理 HTML 标签"""
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", "", text)
    text = unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:300]


def is_recent(entry, hours=HOURS_LOOKBACK):
    """检查是否在时间窗口内"""
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=hours)

    for field in ["published_parsed", "updated_parsed"]:
        t = getattr(entry, field, None)
        if t:
            try:
                dt = datetime(*t[:6], tzinfo=timezone.utc)
                return dt > cutoff
            except:
                pass
    return True  # 无时间戳默认保留


def safe_get(url, timeout=15, **kwargs):
    """安全请求"""
    headers = kwargs.pop("headers", {})
    headers.setdefault("User-Agent", "Mozilla/5.0 (compatible; AI-Daily-Briefing/1.0)")
    try:
        resp = requests.get(url, timeout=timeout, headers=headers, **kwargs)
        resp.raise_for_status()
        return resp
    except Exception as e:
        print(f"  ⚠️ 请求失败 {url}: {e}", file=sys.stderr)
        return None


# ===== 数据源采集 =====

def fetch_verge_ai():
    """The Verge AI — RSS"""
    print("📰 Fetching The Verge AI...")
    items = []
    feed = feedparser.parse("https://www.theverge.com/rss/ai-artificial-intelligence/index.xml")
    for entry in feed.entries[:MAX_ITEMS_PER_SOURCE]:
        if not is_recent(entry):
            continue
        items.append({
            "source": "The Verge",
            "title": clean_html(entry.get("title", "")),
            "summary": clean_html(entry.get("summary", "")),
            "link": entry.get("link", ""),
            "lang": "en",
        })
    print(f"  ✅ {len(items)} items")
    return items


def fetch_techcrunch_ai():
    """TechCrunch AI — RSS"""
    print("📰 Fetching TechCrunch AI...")
    items = []
    feed = feedparser.parse("https://techcrunch.com/category/artificial-intelligence/feed/")
    for entry in feed.entries[:MAX_ITEMS_PER_SOURCE]:
        if not is_recent(entry):
            continue
        items.append({
            "source": "TechCrunch",
            "title": clean_html(entry.get("title", "")),
            "summary": clean_html(entry.get("summary", "")),
            "link": entry.get("link", ""),
            "lang": "en",
        })
    print(f"  ✅ {len(items)} items")
    return items


def fetch_hackernews():
    """Hacker News — Algolia API，按 AI 相关 story 热度排序"""
    print("📰 Fetching Hacker News...")
    items = []
    # 搜索 AI 相关的热门 story（过去 24 小时）
    url = "https://hn.algolia.com/api/v1/search_by_date"
    params = {
        "query": "AI LLM GPT Claude Gemini OpenAI Anthropic",
        "tags": "story",
        "hitsPerPage": 30,
    }
    resp = safe_get(url, params=params)
    if resp:
        data = resp.json()
        # 按热度排序，取前 N
        hits = sorted(data.get("hits", []), key=lambda x: x.get("points", 0), reverse=True)
        for hit in hits[:MAX_ITEMS_PER_SOURCE]:
            title = hit.get("title", "")
            if not title:
                continue
            items.append({
                "source": "Hacker News",
                "title": clean_html(title),
                "summary": f"💬 {hit.get('points', 0)} points | {hit.get('num_comments', 0)} comments",
                "link": hit.get("url") or f"https://news.ycombinator.com/item?id={hit.get('objectID', '')}",
                "lang": "en",
                "points": hit.get("points", 0),
            })
    print(f"  ✅ {len(items)} items")
    return items


def fetch_qbitai():
    """量子位 — HTML 抓取"""
    print("📰 Fetching 量子位...")
    items = []
    resp = safe_get("https://www.qbitai.com/")
    if resp:
        soup = BeautifulSoup(resp.text, "html.parser")
        # 直接抓有意义的链接
        links = soup.find_all("a", href=True)
        seen = set()
        for link in links:
            href = link.get("href", "")
            title = clean_html(link.get_text())
            if len(title) < 10 or href in seen:
                continue
            if not href.startswith("http"):
                href = "https://www.qbitai.com" + href
            if "qbitai.com" not in href:
                continue
            seen.add(href)
            items.append({
                "source": "量子位",
                "title": title,
                "summary": "",
                "link": href,
                "lang": "zh",
            })
            if len(items) >= MAX_ITEMS_PER_SOURCE:
                break
    print(f"  ✅ {len(items)} items")
    return items


def fetch_arxiv():
    """arXiv cs.AI — API 抓取最新论文"""
    print("📰 Fetching arXiv cs.AI...")
    items = []
    try:
        import arxiv
        client = arxiv.Client()
        search = arxiv.Search(
            query="cat:cs.AI",
            max_results=MAX_ITEMS_PER_SOURCE,
            sort_by=arxiv.SortCriterion.SubmittedDate,
            sort_order=arxiv.SortOrder.Descending,
        )
        for result in client.results(search):
            items.append({
                "source": "arXiv",
                "title": clean_html(result.title),
                "summary": clean_html(result.summary[:200]),
                "link": result.entry_id,
                "lang": "en",
                "authors": ", ".join(a.name for a in result.authors[:3]),
            })
    except Exception as e:
        print(f"  ⚠️ arXiv error: {e}", file=sys.stderr)
    print(f"  ✅ {len(items)} items")
    return items


def fetch_bestblogs():
    """BestBlogs.dev — RSS，人工智能分类"""
    print("📰 Fetching BestBlogs.dev...")
    items = []
    feed = feedparser.parse("https://www.bestblogs.dev/feeds/rss")
    for entry in feed.entries[:MAX_ITEMS_PER_SOURCE]:
        if not is_recent(entry):
            continue
        # 过滤 AI 相关
        tags = [t.get("term", "").lower() for t in entry.get("tags", [])]
        title = clean_html(entry.get("title", ""))
        summary = clean_html(entry.get("summary", ""))
        text = (title + " " + summary + " " + " ".join(tags)).lower()
        ai_keywords = ["ai", "人工智能", "llm", "大模型", "机器学习", "深度学习", "gpt", "claude", "gemini", "transformer"]
        if not any(kw in text for kw in ai_keywords):
            continue
        items.append({
            "source": "BestBlogs",
            "title": title,
            "summary": summary,
            "link": entry.get("link", ""),
            "lang": "zh",
        })
    print(f"  ✅ {len(items)} items")
    return items


# ===== 简报生成 =====

def classify_items(all_items):
    """将采集内容分类到 4 个板块"""
    categories = {
        "new_models_tools": [],   # 新模型 / 新工具
        "github_projects": [],    # GitHub 项目
        "hot_topics": [],         # X/社区讨论热点
        "worth_reading": [],      # 值得深入阅读
    }

    for item in all_items:
        title = item["title"].lower()
        summary = item.get("summary", "").lower()
        text = title + " " + summary

        # GitHub 项目
        if any(kw in text for kw in ["github", "open source", "开源", "repo", "repository", "release", "v2.", "v3.", "v4."]):
            categories["github_projects"].append(item)
        # 新模型/新工具
        elif any(kw in text for kw in [
            "launch", "release", "announce", "introduce", "发布", "推出", "上线",
            "model", "模型", "gpt", "claude", "gemini", "llama", "mistral", "qwen",
            "new tool", "新工具", "api", "sdk", "framework",
        ]):
            categories["new_models_tools"].append(item)
        # 社区讨论热点
        elif item["source"] in ["Hacker News"] or any(kw in text for kw in [
            "debate", "讨论", "controversy", "opinion", "为什么", "why",
        ]):
            categories["hot_topics"].append(item)
        # 默认归入值得阅读
        else:
            categories["worth_reading"].append(item)

    return categories


def format_briefing(categories):
    """格式化简报"""
    date_str = NOW.strftime("%Y-%m-%d")
    weekday = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"][NOW.weekday()]

    lines = []
    lines.append(f"🤖 AI 每日早报 | {date_str} {weekday}")
    lines.append("=" * 40)
    lines.append("")

    sections = [
        ("🔬 今天值得关注的新模型 / 新工具", "new_models_tools"),
        ("📦 GitHub 上比较有意思的项目", "github_projects"),
        ("🔥 社区讨论热点", "hot_topics"),
        ("📚 值得后续单独研究的文章或教程", "worth_reading"),
    ]

    for title, key in sections:
        items = categories[key]
        lines.append(title)
        lines.append("-" * 36)
        if not items:
            lines.append("  (今日暂无)")
        else:
            for i, item in enumerate(items[:8], 1):
                src = f"[{item['source']}]"
                lines.append(f"{i}. {src} {item['title']}")
                if item.get("summary"):
                    lines.append(f"   {item['summary'][:100]}")
                if item.get("link"):
                    lines.append(f"   🔗 {item['link']}")
                lines.append("")

    # 统计
    total = sum(len(v) for v in categories.values())
    lines.append("=" * 40)
    lines.append(f"📊 共采集 {total} 条 | 来源: The Verge, TechCrunch, HN, 量子位, arXiv, BestBlogs")
    lines.append(f"⏰ 生成时间: {NOW.strftime('%H:%M CST')}")

    return "\n".join(lines)


# ===== 主流程 =====

def main():
    print(f"🚀 AI Daily Briefing — {NOW.strftime('%Y-%m-%d %H:%M')}")
    print("=" * 40)

    # 采集
    all_items = []
    sources = [
        fetch_verge_ai,
        fetch_techcrunch_ai,
        fetch_hackernews,
        fetch_qbitai,
        fetch_arxiv,
        fetch_bestblogs,
    ]
    for fetch_fn in sources:
        try:
            items = fetch_fn()
            all_items.extend(items)
        except Exception as e:
            print(f"  ❌ {fetch_fn.__name__} failed: {e}", file=sys.stderr)

    print(f"\n📦 Total: {len(all_items)} items from all sources")

    # 分类
    categories = classify_items(all_items)

    # 保存到数据库
    from db import save_items, get_stats
    total_saved = 0
    for cat_key, cat_items in categories.items():
        saved, _ = save_items(cat_items, category=cat_key)
        total_saved += saved
    stats = get_stats()
    print(f"💾 数据库: 本次新增 {total_saved} 条，今日共 {stats['total']} 条")

    # 生成简报
    briefing = format_briefing(categories)

    # 输出
    print("\n" + briefing)

    # 保存到文件
    output_dir = Path(__file__).parent / "output"
    output_dir.mkdir(exist_ok=True)
    output_file = output_dir / f"briefing_{NOW.strftime('%Y%m%d')}.md"
    output_file.write_text(briefing, encoding="utf-8")
    print(f"\n💾 Saved to: {output_file}")

    return briefing


if __name__ == "__main__":
    main()
