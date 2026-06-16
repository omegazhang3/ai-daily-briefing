#!/usr/bin/env python3
"""
SQLite 数据库模块 — 存储和查询 AI 早报数据
"""

import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

DB_PATH = Path(__file__).parent / "data" / "briefing.db"

CST = timezone(timedelta(hours=8))


def get_db():
    """获取数据库连接"""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    """初始化数据库表"""
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS articles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT NOT NULL,
            title TEXT NOT NULL,
            summary TEXT,
            link TEXT,
            lang TEXT DEFAULT 'en',
            category TEXT,
            points INTEGER DEFAULT 0,
            authors TEXT,
            fetched_at TEXT NOT NULL,
            date TEXT NOT NULL,
            UNIQUE(link, date)
        );

        CREATE INDEX IF NOT EXISTS idx_articles_date ON articles(date);
        CREATE INDEX IF NOT EXISTS idx_articles_source ON articles(source);
        CREATE INDEX IF NOT EXISTS idx_articles_category ON articles(category);
        CREATE INDEX IF NOT EXISTS idx_articles_lang ON articles(lang);
    """)
    conn.commit()
    conn.close()


def save_items(items, category=None):
    """保存采集结果到数据库，自动去重"""
    conn = get_db()
    now = datetime.now(CST).isoformat()
    date = datetime.now(CST).strftime("%Y-%m-%d")
    saved = 0

    for item in items:
        try:
            conn.execute("""
                INSERT OR IGNORE INTO articles
                (source, title, summary, link, lang, category, points, authors, fetched_at, date)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                item.get("source", ""),
                item.get("title", ""),
                item.get("summary", ""),
                item.get("link", ""),
                item.get("lang", "en"),
                category,
                item.get("points", 0),
                item.get("authors", ""),
                now,
                date,
            ))
            if conn.total_changes:
                saved += 1
        except sqlite3.IntegrityError:
            pass  # 重复链接，跳过

    conn.commit()
    total = conn.execute("SELECT COUNT(*) FROM articles WHERE date = ?", (date,)).fetchone()[0]
    conn.close()
    return saved, total


def query_articles(date=None, source=None, category=None, lang=None, limit=50):
    """查询文章"""
    conn = get_db()
    conditions = []
    params = []

    if date:
        conditions.append("date = ?")
        params.append(date)
    if source:
        conditions.append("source = ?")
        params.append(source)
    if category:
        conditions.append("category = ?")
        params.append(category)
    if lang:
        conditions.append("lang = ?")
        params.append(lang)

    where = "WHERE " + " AND ".join(conditions) if conditions else ""
    rows = conn.execute(f"""
        SELECT * FROM articles {where}
        ORDER BY points DESC, fetched_at DESC
        LIMIT ?
    """, params + [limit]).fetchall()

    conn.close()
    return [dict(r) for r in rows]


def get_stats(date=None):
    """获取统计信息"""
    conn = get_db()
    if not date:
        date = datetime.now(CST).strftime("%Y-%m-%d")

    total = conn.execute("SELECT COUNT(*) FROM articles WHERE date = ?", (date,)).fetchone()[0]
    by_source = conn.execute("""
        SELECT source, COUNT(*) as cnt FROM articles WHERE date = ? GROUP BY source ORDER BY cnt DESC
    """, (date,)).fetchall()
    by_lang = conn.execute("""
        SELECT lang, COUNT(*) as cnt FROM articles WHERE date = ? GROUP BY lang
    """, (date,)).fetchall()
    by_category = conn.execute("""
        SELECT category, COUNT(*) as cnt FROM articles WHERE date = ? GROUP BY category ORDER BY cnt DESC
    """, (date,)).fetchall()

    conn.close()
    return {
        "date": date,
        "total": total,
        "by_source": {r["source"]: r["cnt"] for r in by_source},
        "by_lang": {r["lang"]: r["cnt"] for r in by_lang},
        "by_category": {r["category"]: r["cnt"] for r in by_category if r["category"]},
    }


def get_dates():
    """获取所有有数据的日期"""
    conn = get_db()
    rows = conn.execute("SELECT DISTINCT date FROM articles ORDER BY date DESC").fetchall()
    conn.close()
    return [r["date"] for r in rows]


# 初始化
init_db()
