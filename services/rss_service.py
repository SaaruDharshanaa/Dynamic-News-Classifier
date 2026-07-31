import feedparser

def fetch_news(rss_url, limit=10):
    feed = feedparser.parse(rss_url)

    news = []

    for entry in feed.entries[:limit]:
        news.append({
            "title": entry.get("title", ""),
            "summary": entry.get("summary", ""),
            "link": entry.get("link", ""),
            "published": entry.get("published", "")
        })

    return news