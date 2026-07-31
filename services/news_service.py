from services.rss_service import fetch_news
from services.rss_sources import RSS_SOURCES
from classifier import classify_article


def get_latest_news(source="BBC", limit=10):
    """
    Fetch the latest news and classify each article using AI.
    """

    rss_url = RSS_SOURCES.get(source)

    if not rss_url:
        raise ValueError(f"Unknown news source: {source}")

    news = fetch_news(rss_url, limit)

    for article in news:
        try:
            prediction = classify_article(
                article["title"],
                article["summary"]
            )

            article["main_category"] = prediction["main_category"]
            article["subcategory"] = prediction["subcategory"]
            article["tags"] = ", ".join(prediction["tags"])
            article["confidence"] = f"{prediction['confidence']:.0%}"
            article["ai_summary"] = prediction["summary"]

        except Exception:
            article["main_category"] = "Unknown"
            article["subcategory"] = "-"
            article["tags"] = "-"
            article["confidence"] = "-"
            article["ai_summary"] = "AI classification failed."

    return news