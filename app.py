"""FastAPI website for uploading and dynamically classifying news datasets."""

from __future__ import annotations

import base64
from collections import Counter
from io import BytesIO
from typing import Any

import pandas as pd
from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from classifier import classify_article
from services.news_service import get_latest_news
live_news_cache = []
app = FastAPI(title="Dynamic News Classifier")
templates = Jinja2Templates(directory="templates")

ALLOWED_EXTENSIONS = {"csv", "xlsx"}

def normalize_original_category(
    category: str,
    title: str = "",
    content: str = "",
) -> str:
    """
    Convert HuffPost categories into expected broad categories.
    U.S. NEWS is handled intelligently using article title/content.
    """
    value = category.strip().upper()
    article_text = f"{title} {content}".lower()

    # U.S. NEWS contains many different real-world topics.
    if value == "U.S. NEWS":
        if any(word in article_text for word in [
            "covid", "vaccine", "booster", "hospital",
            "doctor", "health", "medicine", "disease",
        ]):
            return "Health"

        if any(word in article_text for word in [
            "murder", "death", "dead", "police", "crime",
            "charged", "arrested", "lawsuit", "court",
            "assault", "punching", "killed",
        ]):
            return "Crime"

        if any(word in article_text for word in [
            "actor", "actress", "movie", "film", "music",
            "celebrity", "television", "tv", "documentary",
            "comedian", "funny",
        ]):
            return "Entertainment"

        if any(word in article_text for word in [
            "solar", "climate", "wildlife", "pollution",
            "renewable", "environment", "hurricane",
        ]):
            return "Environment"

        if any(word in article_text for word in [
            "technology", "artificial intelligence", " ai ",
            "software", "cybersecurity", "smartphone",
        ]):
            return "Technology"

        if any(word in article_text for word in [
            "stock", "bank", "business", "finance",
            "economy", "company",
        ]):
            return "Business"

        if any(word in article_text for word in [
            "school", "university", "student", "exam",
        ]):
            return "Education"

        if any(word in article_text for word in [
            "cricket", "football", "sports", "match",
        ]):
            return "Sports"

        # Default for genuinely political U.S. News.
        return "Politics"

    category_mapping = {
        "WORLD NEWS": "World",
        "WORLDPOST": "World",

        "POLITICS": "Politics",

        "CRIME": "Crime",

        "BUSINESS": "Business",
        "MONEY": "Business",

        "TECH": "Technology",

        "SCIENCE": "Science",

        "SPORTS": "Sports",

        "COMEDY": "Entertainment",
        "ENTERTAINMENT": "Entertainment",
        "ARTS": "Entertainment",
        "CULTURE & ARTS": "Entertainment",
        "MEDIA": "Entertainment",
        "CELEBRITY": "Entertainment",

        "PARENTING": "Lifestyle",
        "FOOD & DRINK": "Lifestyle",
        "STYLE": "Lifestyle",
        "TRAVEL": "Lifestyle",
        "HOME & LIVING": "Lifestyle",
        "WEDDINGS": "Lifestyle",

        "WELLNESS": "Health",
        "HEALTHY LIVING": "Health",
        "HEALTH": "Health",

        "EDUCATION": "Education",

        "ENVIRONMENT": "Environment",
        "GREEN": "Environment",

        "LOCAL": "Local",
    }

    return category_mapping.get(value, "Uncategorized")
def get_expected_category(
    original_category: str,
    title: str,
    content: str,
) -> str:
    """
    Produces a fair expected category for the HuffPost dataset.
    U.S. NEWS is classified using its actual article topic.
    """
    source_category = original_category.strip().upper()
    article_text = f"{title} {content}".lower()

    if source_category == "U.S. NEWS":
        if any(word in article_text for word in [
            "covid", "vaccine", "booster", "hospital",
            "doctor", "medicine", "health", "disease",
        ]):
            return "Health"

        if any(word in article_text for word in [
            "murder", "dead", "death", "police", "charged",
            "arrest", "assault", "crime", "punching",
            "killed", "lawsuit", "court",
        ]):
            return "Crime"

        if any(word in article_text for word in [
            "taliban", "afghanistan", "prisoner swap",
            "foreign", "international", "diplomacy",
        ]):
            return "World"

        if any(word in article_text for word in [
            "movie", "film", "actor", "celebrity", "tv",
            "television", "documentary", "funny", "music",
        ]):
            return "Entertainment"

        if any(word in article_text for word in [
            "hurricane", "climate", "solar", "renewable",
            "wildlife", "environment",
        ]):
            return "Environment"

        if any(word in article_text for word in [
            "software", "technology", "cybersecurity",
            "artificial intelligence", "smartphone",
        ]):
            return "Technology"

        if any(word in article_text for word in [
            "business", "finance", "bank", "shares",
            "economy", "stock market",
        ]):
            return "Business"

        if any(word in article_text for word in [
            "school", "university", "student", "exam",
        ]):
            return "Education"

        if any(word in article_text for word in [
            "cricket", "football", "basketball", "sports",
        ]):
            return "Sports"

        return "Politics"

    return normalize_original_category(original_category)

def detect_column(columns: list[str], possibilities: list[str]) -> str | None:
    """Find a column while ignoring upper/lowercase and extra spaces."""
    normalized = {column.strip().lower(): column for column in columns}

    for name in possibilities:
        if name in normalized:
            return normalized[name]

    return None


def read_dataset(filename: str, file_content: bytes) -> pd.DataFrame:
    """Read a CSV or Excel file without saving it to disk."""
    extension = filename.rsplit(".", 1)[-1].lower()
    file_buffer = BytesIO(file_content)

    if extension == "csv":
        return pd.read_csv(file_buffer)

    if extension == "xlsx":
        return pd.read_excel(file_buffer)

    raise ValueError("Only CSV and XLSX files are supported.")


@app.get("/", response_class=HTMLResponse)
def home(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "results": None,
            "error": None,
            "message": None,
            "evaluation_message": None,
            "dashboard": None,
            "category_data": [],
            "top_tags": [],
            "single_result": None,
            "live_news": [],
        },
    )
@app.get("/fetch-live-news", response_class=HTMLResponse)
async def fetch_live_news(
    request: Request,
    source: str = "BBC",
):
    global live_news_cache

    try:
        live_news = get_latest_news(source, limit=5)
        live_news_cache = live_news

        return templates.TemplateResponse(
            request,
            "index.html",
            {
                "results": None,
                "error": None,
                "message": f"Latest {source} news loaded successfully.",
                "evaluation_message": None,
                "dashboard": None,
                "category_data": [],
                "top_tags": [],
                "single_result": None,
                "live_news": live_news_cache,
                "selected_source": source,
            },
        )

    except Exception as exc:
        return templates.TemplateResponse(
            request,
            "index.html",
            {
                "results": None,
                "error": f"Unable to fetch live news: {exc}",
                "message": None,
                "evaluation_message": None,
                "dashboard": None,
                "category_data": [],
                "top_tags": [],
                "single_result": None,
                "live_news": live_news_cache,
                "selected_source": source,
            },
        )
@app.post("/classify-one", response_class=HTMLResponse)
async def classify_one(
    request: Request,
    title: str = Form(""),
    content: str = Form(""),
) -> HTMLResponse:
    title = title.strip()
    content = content.strip()

    if not content:
        return templates.TemplateResponse(
            request,
            "index.html",
            {
                "results": None,
                "error": "Please enter article content before classifying.",
                "message": None,
                "evaluation_message": None,
                "dashboard": None,
                "category_data": [],
                "top_tags": [],
                "single_result": None,
                "live_news": live_news_cache,
            },
        )

    try:
        prediction = classify_article(title, content)

    except Exception as exc:
        return templates.TemplateResponse(
            request,
            "index.html",
            {
                "results": None,
                "error": (
                    f"Single article classification stopped: {exc}. "
                    "Check that Ollama is running."
                ),
                "message": None,
                "evaluation_message": None,
                "dashboard": None,
                "category_data": [],
                "top_tags": [],
                "single_result": None,
                "live_news": live_news_cache,
            },
        )

    single_result = {
        "title": title or "No title provided",
        "main_category": prediction["main_category"],
        "subcategory": prediction["subcategory"],
        "tags": ", ".join(prediction["tags"]),
        "summary": prediction["summary"],
        "language": prediction["language"],
        "confidence": f"{prediction['confidence']:.0%}",
    }

    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "results": None,
            "error": None,
            "message": "Single news article classified successfully.",
            "evaluation_message": None,
            "dashboard": None,
            "category_data": [],
            "top_tags": [],
            "single_result": single_result,
            "live_news": live_news_cache,
        },
    )

@app.post("/classify", response_class=HTMLResponse)
async def classify_dataset(
    request: Request,
    file: UploadFile = File(...),
    max_rows: int = Form(30),
) -> HTMLResponse:
    filename = file.filename or ""
    extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    allowed_row_limits = {10, 30, 50}

    if max_rows not in allowed_row_limits:
        max_rows = 30

    if extension not in ALLOWED_EXTENSIONS:
        return templates.TemplateResponse(
            request,
            "index.html",
            {
                "results": None,
                "message": None,
                "evaluation_message": None,
                "dashboard": None,
                "category_data": [],
                "top_tags": [],
                "error": "Upload a .csv or .xlsx spreadsheet.",
            },
        )

    try:
        dataset = read_dataset(filename, await file.read())

    except Exception as exc:
        return templates.TemplateResponse(
            request,
            "index.html",
            {
                "results": None,
                "message": None,
                "evaluation_message": None,
                "dashboard": None,
                "category_data": [],
                "top_tags": [],
                "error": f"The file could not be read: {exc}",
            },
        )

    dataset.columns = [str(column).strip() for column in dataset.columns]

    title_column = detect_column(
        dataset.columns.tolist(),
        ["title", "headline", "news_title"],
    )

    text_column = detect_column(
        dataset.columns.tolist(),
        [
            "content",
            "text",
            "article",
            "description",
            "short_description",
            "body",
        ],
    )

    original_category_column = detect_column(
        dataset.columns.tolist(),
        ["category", "original_category", "label"],
    )

    if text_column is None:
        return templates.TemplateResponse(
            request,
            "index.html",
            {
                "results": None,
                "message": None,
                "evaluation_message": None,
                "dashboard": None,
                "category_data": [],
                "top_tags": [],
                "error": (
                    "Your file needs a text column named content, text, article, "
                    "description, short_description, or body."
                ),
            },
        )

    limited_data = dataset.head(max_rows).copy()
    classified_rows: list[dict[str, Any]] = []
    confidence_scores: list[float] = []

    try:
        for _, row in limited_data.iterrows():
            title = row[title_column] if title_column else ""

            prediction = classify_article(
                title,
                row[text_column],
            )

            confidence_scores.append(prediction["confidence"])

            original_category = (
                str(row[original_category_column])
                if original_category_column
                and pd.notna(row[original_category_column])
                else "Not available"
            )
            expected_category = get_expected_category(
            original_category,
            str(title),
            str(row[text_column]),
            )
            if expected_category == "Uncategorized":
              evaluation = "N/A"
            elif expected_category.strip().lower() == prediction["main_category"].strip().lower():
              evaluation = "True Positive (TP) ✅"
            else:
              evaluation = (
        f"False Negative (FN): {expected_category}\n"
        f"False Positive (FP): {prediction['main_category']} ❌"
    )

            classified_rows.append(
                {
                    "Title": str(title) if pd.notna(title) else "",
                    "Original Category": original_category,
                    "Expected Category": expected_category,
                    "Main Category": prediction["main_category"],
                    "Evaluation": evaluation,
                    "Subcategory": prediction["subcategory"],
                    "Tags": ", ".join(prediction["tags"]),
                    "Summary": prediction["summary"],
                    "Language": prediction["language"],
                    "Confidence": f"{prediction['confidence']:.0%}",
                }
            )

    except Exception as exc:
        return templates.TemplateResponse(
            request,
            "index.html",
            {
                "results": None,
                "message": None,
                "evaluation_message": None,
                "dashboard": None,
                "category_data": [],
                "top_tags": [],
                "error": (
                    f"AI classification stopped: {exc}. "
                    "Check that Ollama is running and the model is downloaded."
                ),
            },
        )

    comparable_rows = [
        item
        for item in classified_rows
        if item["Evaluation"] != "Not comparable"
    ]

    matched_rows = [
        item
        for item in comparable_rows
        if item["Evaluation"] == "Match ✅"
    ]

    if comparable_rows:
        accuracy = len(matched_rows) / len(comparable_rows) * 100

        evaluation_message = (
            f"Evaluation: {len(matched_rows)} matches out of "
            f"{len(comparable_rows)} comparable articles "
            f"({accuracy:.1f}%)."
        )
    else:
        evaluation_message = (
            "Evaluation unavailable because the uploaded dataset "
            "has no comparable original categories."
        )

    category_counts = Counter(
        item["Main Category"]
        for item in classified_rows
    )

    highest_category_count = max(category_counts.values(), default=1)

    category_data = [
        {
            "name": category,
            "count": count,
            "width": round((count / highest_category_count) * 100),
        }
        for category, count in category_counts.most_common()
    ]

    tag_counts = Counter()

    for item in classified_rows:
        for tag in item["Tags"].split(","):
            clean_tag = tag.strip()

            if clean_tag:
                tag_counts[clean_tag] += 1

    top_tags = tag_counts.most_common(10)

    average_confidence = (
        sum(confidence_scores) / len(confidence_scores)
        if confidence_scores
        else 0
    )

    dashboard = {
        "total_articles": len(classified_rows),
        "category_count": len(category_counts),
        "average_confidence": f"{average_confidence:.0%}",
        "match_count": len(matched_rows),
    }

    output_frame = pd.DataFrame(classified_rows)
    csv_bytes = output_frame.to_csv(index=False).encode("utf-8")
    download_data = base64.b64encode(csv_bytes).decode("ascii")

    message = (
        f"Classified {len(classified_rows)} of {len(dataset)} rows. "
        f"You selected a maximum of {max_rows} articles."
    )

    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "results": classified_rows,
            "error": None,
            "message": message,
            "evaluation_message": evaluation_message,
            "dashboard": dashboard,
            "category_data": category_data,
            "top_tags": top_tags,
            "download_data": download_data,
            "selected_source": "Dataset Upload",
        },
    )