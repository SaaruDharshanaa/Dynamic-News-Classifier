from services.rss_service import fetch_news
from services.rss_sources import RSS_SOURCES

# Select the news source
source = "BBC"

print(f"\nFetching news from {source}...\n")

news = fetch_news(RSS_SOURCES[source])

print(f"Number of articles: {len(news)}\n")

for i, article in enumerate(news, start=1):
    print(f"{i}. {article['title']}")
    print(f"Published : {article['published']}")
    print(f"Link      : {article['link']}")
    print("-" * 80)