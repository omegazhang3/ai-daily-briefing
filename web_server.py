#!/usr/bin/env python3
"""
AI Daily Briefing Web Server
http://localhost:8066
"""

import sys
import os
import json
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

# 加载主模块
sys.path.insert(0, str(Path(__file__).parent))
from ai_daily_briefing import (
    fetch_verge_ai, fetch_techcrunch_ai, fetch_hackernews,
    fetch_qbitai, fetch_arxiv, fetch_bestblogs,
    classify_items, format_briefing, load_env, NOW, CST
)
from db import save_items, get_stats, query_articles, get_dates

load_env()

PORT = int(os.environ.get("WEB_PORT", "8066"))

# ===== 采集状态 =====
collect_status = {
    "running": False,
    "progress": "",
    "last_run": None,
    "last_stats": None,
    "error": None,
}


def run_collection():
    """后台采集"""
    global collect_status
    if collect_status["running"]:
        return
    collect_status["running"] = True
    collect_status["error"] = None
    collect_status["progress"] = "开始采集..."

    try:
        all_items = []
        sources = [
            ("The Verge AI", fetch_verge_ai),
            ("TechCrunch AI", fetch_techcrunch_ai),
            ("Hacker News", fetch_hackernews),
            ("量子位", fetch_qbitai),
            ("arXiv cs.AI", fetch_arxiv),
            ("BestBlogs.dev", fetch_bestblogs),
        ]

        for name, fn in sources:
            collect_status["progress"] = f"正在采集 {name}..."
            try:
                items = fn()
                all_items.extend(items)
            except Exception as e:
                collect_status["progress"] = f"⚠️ {name} 失败: {e}"

        collect_status["progress"] = f"分类中... ({len(all_items)} 条)"
        categories = classify_items(all_items)

        collect_status["progress"] = "保存到数据库..."
        total_saved = 0
        for cat_key, cat_items in categories.items():
            saved, _ = save_items(cat_items, category=cat_key)
            total_saved += saved

        stats = get_stats()
        collect_status["last_stats"] = stats
        collect_status["last_run"] = datetime.now(CST).strftime("%Y-%m-%d %H:%M")
        collect_status["progress"] = f"✅ 完成！新增 {total_saved} 条，今日共 {stats['total']} 条"

        # 保存 markdown
        output_dir = Path(__file__).parent / "output"
        output_dir.mkdir(exist_ok=True)
        briefing = format_briefing(categories)
        (output_dir / f"briefing_{datetime.now(CST).strftime('%Y%m%d')}.md").write_text(briefing, encoding="utf-8")

    except Exception as e:
        collect_status["error"] = str(e)
        collect_status["progress"] = f"❌ 错误: {e}"
    finally:
        collect_status["running"] = False


# ===== HTML =====
def render_page():
    now = datetime.now(CST)
    date = now.strftime("%Y-%m-%d")
    weekday = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"][now.weekday()]

    # 从数据库读取今日数据
    articles = query_articles(date=date, limit=200)
    stats = get_stats(date=date)

    # 按分类分组
    cats = {"new_models_tools": [], "github_projects": [], "hot_topics": [], "worth_reading": []}
    for a in articles:
        cat = a.get("category", "worth_reading")
        if cat in cats:
            cats[cat].append(a)

    sections_config = [
        ("🔬", "今天值得关注的新模型 / 新工具", "new_models_tools"),
        ("📦", "GitHub 上比较有意思的项目", "github_projects"),
        ("🔥", "社区讨论热点", "hot_topics"),
        ("📚", "值得后续单独研究的文章或教程", "worth_reading"),
    ]

    sections_html = ""
    for emoji, title, key in sections_config:
        items = cats.get(key, [])
        items_html = ""
        if not items:
            items_html = '<div class="empty">今日暂无 — 点击上方「收集信息」获取最新数据</div>'
        else:
            for item in items[:10]:
                lang = item.get("lang", "en")
                lang_label = "EN" if lang == "en" else "中"
                summary = item.get("summary", "")
                summary_html = f'<div class="summary">{summary[:120]}</div>' if summary else ""
                points_html = ""
                if item.get("points"):
                    points_html = f'<div class="points">💬 {item["points"]} points</div>'
                items_html += f'''
<div class="item">
  <div class="item-header">
    <div class="item-title">
      <span class="lang-tag lang-{lang}">{lang_label}</span>
      <a href="{item.get("link", "#")}" target="_blank">{item.get("title", "")}</a>
    </div>
    <span class="source">{item.get("source", "")}</span>
  </div>
  {summary_html}{points_html}
</div>'''
        sections_html += f'''
<div class="section">
  <div class="section-title"><span class="emoji">{emoji}</span> {title}</div>
  {items_html}
</div>'''

    # 历史日期
    dates = get_dates()
    history_html = ""
    for d in dates[:7]:
        cls = "active" if d == date else ""
        history_html += f'<a href="/?date={d}" class="date-btn {cls}">{d}</a>'

    # 统计
    en_count = stats.get("by_lang", {}).get("en", 0)
    zh_count = stats.get("by_lang", {}).get("zh", 0)
    total = stats.get("total", 0)

    # 采集状态
    status_text = collect_status["progress"] or "就绪"
    running = collect_status["running"]
    last_run = collect_status["last_run"] or "从未运行"
    btn_text = "⏳ 采集中..." if running else "🔄 收集信息"
    btn_disabled = "disabled" if running else ""

    return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>AI 每日早报 | {date}</title>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background: #0a0a1a; color: #e0e0e0; min-height: 100vh; }}
.container {{ max-width: 900px; margin: 0 auto; padding: 20px; }}
header {{ text-align: center; padding: 20px 0 10px; }}
header h1 {{ font-size: 28px; color: #fff; margin-bottom: 8px; }}
.header-meta {{ color: #888; font-size: 14px; margin-bottom: 12px; }}
.collect-bar {{ background: #111122; border-radius: 12px; padding: 14px 18px; margin: 16px 0; display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }}
.collect-btn {{ background: linear-gradient(135deg, #4fc3f7, #0288d1); color: #fff; border: none; border-radius: 8px; padding: 10px 24px; cursor: pointer; font-size: 14px; font-weight: 600; transition: all 0.2s; }}
.collect-btn:hover {{ transform: scale(1.03); box-shadow: 0 4px 16px rgba(79,195,247,0.3); }}
.collect-btn:disabled {{ background: #333; cursor: not-allowed; transform: none; box-shadow: none; }}
.collect-status {{ flex: 1; font-size: 13px; color: #888; min-width: 200px; }}
.collect-status.running {{ color: #ff9800; }}
.collect-status.done {{ color: #66bb6a; }}
.last-run {{ font-size: 12px; color: #555; }}
.stats {{ display: flex; gap: 10px; justify-content: center; flex-wrap: wrap; margin: 16px 0; }}
.stat {{ background: #1a1a2e; border-radius: 8px; padding: 6px 14px; font-size: 13px; }}
.stat span {{ color: #4fc3f7; font-weight: 600; }}
.dates {{ display: flex; gap: 8px; justify-content: center; flex-wrap: wrap; margin: 12px 0; }}
.date-btn {{ background: #1a1a2e; color: #888; border: 1px solid #333; border-radius: 6px; padding: 4px 12px; font-size: 12px; text-decoration: none; transition: all 0.2s; }}
.date-btn:hover {{ border-color: #4fc3f7; color: #4fc3f7; }}
.date-btn.active {{ background: #4fc3f7; color: #0f0f1a; border-color: #4fc3f7; }}
.section {{ margin: 24px 0; }}
.section-title {{ font-size: 18px; font-weight: 600; color: #fff; padding: 12px 0 8px; border-bottom: 1px solid #222; display: flex; align-items: center; gap: 8px; }}
.section-title .emoji {{ font-size: 22px; }}
.item {{ background: #111122; border-radius: 10px; padding: 14px 18px; margin: 10px 0; transition: background 0.2s; }}
.item:hover {{ background: #1a1a33; }}
.item-header {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; }}
.item-title {{ font-size: 15px; font-weight: 500; color: #fff; flex: 1; }}
.item-title a {{ color: #fff; text-decoration: none; }}
.item-title a:hover {{ color: #4fc3f7; text-decoration: underline; }}
.source {{ font-size: 11px; color: #888; background: #1a1a2e; padding: 2px 8px; border-radius: 10px; white-space: nowrap; }}
.summary {{ font-size: 13px; color: #888; margin-top: 6px; line-height: 1.5; }}
.points {{ font-size: 12px; color: #ff9800; margin-top: 4px; }}
.empty {{ color: #555; font-size: 14px; padding: 12px 0; font-style: italic; }}
.lang-tag {{ display: inline-block; font-size: 10px; padding: 1px 6px; border-radius: 4px; margin-right: 4px; }}
.lang-en {{ background: #1a2a1a; color: #66bb6a; }}
.lang-zh {{ background: #2a1a1a; color: #ef5350; }}
footer {{ text-align: center; padding: 30px 0; color: #444; font-size: 12px; }}
@media (max-width: 600px) {{
  .container {{ padding: 12px; }}
  header h1 {{ font-size: 22px; }}
  .collect-bar {{ flex-direction: column; align-items: stretch; }}
}}
</style>
</head>
<body>
<div class="container">
  <header>
    <h1>🤖 AI 每日早报</h1>
    <div class="header-meta">{date} {weekday}</div>
  </header>

  <div class="collect-bar">
    <button class="collect-btn" id="collectBtn" onclick="startCollect()" {btn_disabled}>{btn_text}</button>
    <div class="collect-status" id="status">{status_text}</div>
    <div class="last-run">上次采集: {last_run}</div>
  </div>

  <div class="stats">
    <div class="stat">📰 英文 <span>{en_count}</span> 条</div>
    <div class="stat">🇨🇳 中文 <span>{zh_count}</span> 条</div>
    <div class="stat">📊 总计 <span>{total}</span> 条</div>
  </div>

  <div class="dates">{history_html}</div>

  {sections_html}

  <footer>
    来源: The Verge · TechCrunch · Hacker News · 量子位 · arXiv · BestBlogs<br>
    数据存储: SQLite | Powered by ai-daily-briefing
  </footer>
</div>
<script>
function startCollect() {{
  const btn = document.getElementById('collectBtn');
  const status = document.getElementById('status');
  btn.disabled = true;
  btn.textContent = '⏳ 采集中...';
  status.className = 'collect-status running';
  status.textContent = '启动采集中...';

  fetch('/api/collect', {{ method: 'POST' }})
    .then(r => r.json())
    .then(d => {{
      status.textContent = d.message;
      // 轮询状态
      pollStatus();
    }})
    .catch(e => {{
      status.textContent = '❌ 请求失败: ' + e;
      btn.disabled = false;
      btn.textContent = '🔄 收集信息';
    }});
}}

function pollStatus() {{
  const interval = setInterval(() => {{
    fetch('/api/status')
      .then(r => r.json())
      .then(d => {{
        const status = document.getElementById('status');
        const btn = document.getElementById('collectBtn');
        status.textContent = d.progress;
        if (d.running) {{
          status.className = 'collect-status running';
        }} else {{
          status.className = 'collect-status done';
          btn.disabled = false;
          btn.textContent = '🔄 收集信息';
          clearInterval(interval);
          // 刷新页面
          setTimeout(() => location.reload(), 1500);
        }}
      }});
  }}, 1500);
}}
</script>
</body>
</html>'''


# ===== HTTP Handler =====
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)

        if parsed.path == "/api/status":
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps(collect_status, ensure_ascii=False).encode("utf-8"))
            return

        if parsed.path == "/api/stats":
            params = parse_qs(parsed.query)
            date = params.get("date", [None])[0]
            stats = get_stats(date)
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps(stats, ensure_ascii=False).encode("utf-8"))
            return

        # 主页面
        html = render_page()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(html.encode("utf-8"))

    def do_POST(self):
        if self.path == "/api/collect":
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()

            if collect_status["running"]:
                self.wfile.write(json.dumps({"message": "采集中，请稍候..."}).encode("utf-8"))
            else:
                thread = threading.Thread(target=run_collection, daemon=True)
                thread.start()
                self.wfile.write(json.dumps({"message": "采集已启动"}).encode("utf-8"))
            return

        self.send_response(404)
        self.end_headers()

    def log_message(self, format, *args):
        print(f"[{datetime.now().strftime('%H:%M')}] {args[0]}")


def main():
    print(f"🌐 AI Daily Briefing Web Server")
    print(f"   http://localhost:{PORT}")
    print(f"   Press Ctrl+C to stop")
    server = HTTPServer(("0.0.0.0", PORT), Handler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n👋 Stopped")
        server.server_close()


if __name__ == "__main__":
    main()
