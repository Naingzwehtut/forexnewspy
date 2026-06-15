
import feedparser
import requests
from datetime import datetime, timedelta, timezone
from dateutil import parser as date_parser
from bs4 import BeautifulSoup
from itertools import chain
import inquirer
import pyperclip

# List of RSS feeds
rss_feeds = [
    "https://www.investing.com/rss/news_25.rss",
    "https://www.fxstreet.com/rss/news",
    "https://www.fxstreet.com/rss/analysis",
    "https://investinglive.com/feed/",
    "https://www.actionforex.com/feed/",
    "https://www.fxempire.com/api/v1/en/articles/rss/news" 
]

# Clean HTML tags
def clean_html(text):
    return BeautifulSoup(text or "", "html.parser").get_text()

# Convert date string to UTC datetime
def parse_date(date_str):
    try:
        dt = date_parser.parse(date_str)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        else:
            dt = dt.astimezone(timezone.utc)
        return dt
    except Exception:
        return None

# Fetch and parse a feed
def fetch_feed(url):
    headers = {"User-Agent": "Mozilla/5.0 (compatible; MyRSSReader/1.0)"}
    try:
        response = requests.get(url, headers=headers, timeout=10)
        feed = feedparser.parse(response.content)
    except Exception as e:
        print(f"⚠ Error fetching {url}: {e}")
        return []

    source_name = feed.feed.get("title", url)
    articles = []

    for entry in feed.entries:
        summary = clean_html(entry.get("summary", entry.get("description", "")))
        articles.append({
            "title": entry.get("title", "").strip(),
            "link": entry.get("link", ""),
            "summary": summary,
            "published": parse_date(entry.get("published", "")),
            "source": source_name,
            "author": entry.get("author", "")
        })
    return articles

# User selects date filter
choices = [
    ("Today", "today"),
    ("Yesterday", "yesterday"),
    ("Today & Yesterday", "both"),
    ("This Week", "this_week")
]
answer = inquirer.prompt([
    inquirer.List('date_filter', message="Select news date range", choices=choices)
])["date_filter"]

# Date references (UTC)
today = datetime.now(timezone.utc).date()
yesterday = today - timedelta(days=1)
start_of_week = today - timedelta(days=today.weekday())

# Fetch & merge all feeds
all_articles = list(chain.from_iterable(fetch_feed(url) for url in rss_feeds))
all_articles.sort(key=lambda x: x["published"] or datetime.min.replace(tzinfo=timezone.utc), reverse=True)

# Filter by selected date
if answer == "today":
    filtered_articles = [a for a in all_articles if a["published"] and a["published"].date() == today]
elif answer == "yesterday":
    filtered_articles = [a for a in all_articles if a["published"] and a["published"].date() == yesterday]
elif answer == "both":
    filtered_articles = [a for a in all_articles if a["published"] and a["published"].date() in (today, yesterday)]
elif answer == "this_week":
    filtered_articles = [a for a in all_articles if a["published"] and a["published"].date() >= start_of_week]
else:
    filtered_articles = []

# Prepare output
output_text = ""
for art in filtered_articles:
    output_text += f"[{art['source']}] {art['title']}\n"
    output_text += f"Published: {art['published']} | Author: {art['author']}\n"
    output_text += f"Link: {art['link']}\n"
    output_text += f"Summary: {art['summary']}\n\n"

# Print to terminal
print(output_text)

# Save links
links_only = "\n".join(a["link"] for a in filtered_articles if a.get("link"))
with open("news_links.txt", "w", encoding="utf-8") as f:
    f.write(links_only)
print("🔗 All links saved to news_links.txt")

# Copy all to clipboard
pyperclip.copy(output_text)
print("✅ All news copied to clipboard!")

# Save to TXT file
with open("news_output.txt", "w", encoding="utf-8") as f:
    f.write(output_text)
print("💾 News saved to news_output.txt")

input("Press Enter to exit...")
