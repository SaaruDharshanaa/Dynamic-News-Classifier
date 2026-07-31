from services.news_service import get_latest_news

news = get_latest_news()

print(f"Articles: {len(news)}\n")

for article in news:
    print(article["title"])