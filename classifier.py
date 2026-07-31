"""Controlled local-AI news classification logic."""

from __future__ import annotations

import json
from typing import Any

import ollama

MODEL_NAME = "llama3.2:3b"
MAX_ARTICLE_CHARACTERS = 6000

MAIN_CATEGORIES = [
    "Politics",
    "Business",
    "Technology",
    "Sports",
    "Health",
    "Entertainment",
    "Science",
    "Crime",
    "Education",
    "Lifestyle",
    "Environment",
    "World",
    "Local",
    "Uncategorized",
]

CATEGORY_ALIASES = {
    "political": "Politics",
    "government": "Politics",
    "policy": "Politics",
    "elections": "Politics",
    "economy": "Business",
    "finance": "Business",
    "financial": "Business",
    "stock market": "Business",
    "tech": "Technology",
    "artificial intelligence": "Technology",
    "ai": "Technology",
    "cybersecurity": "Technology",
    "transport": "Technology",
    "railway": "Technology",
    "sport": "Sports",
    "sports news": "Sports",
    "medical": "Health",
    "medicine": "Health",
    "healthcare": "Health",
    "movies": "Entertainment",
    "music": "Entertainment",
    "celebrity": "Entertainment",
    "research": "Science",
    "space": "Science",
    "criminal": "Crime",
    "cybercrime": "Crime",
    "school": "Education",
    "university": "Education",
    "travel": "Lifestyle",
    "food": "Lifestyle",
    "fashion": "Lifestyle",
    "climate": "Environment",
    "renewable energy": "Environment",
    "solar energy": "Environment",
    "wildlife": "Environment",
    "international": "World",
    "global": "World",
    "diplomacy": "World",
    "community": "Local",
    "civic": "Local",
    "local news": "Local",
}


def clean_text(value: Any) -> str:
    """Convert empty values safely into text."""
    if value is None:
        return ""

    text = str(value).strip()

    if text.lower() == "nan":
        return ""

    return text


def clean_tags(value: Any) -> list[str]:
    """Return a clean list of up to six tags."""
    if not isinstance(value, list):
        return []

    return [
        str(tag).strip()
        for tag in value
        if str(tag).strip()
    ][:6]


def infer_category_from_keywords(text: str) -> str:
    """Fallback if Ollama returns an unsupported category."""
    lower_text = text.lower()

    keyword_rules = [
        (
            "Health",
            [
                "covid", "vaccine", "booster", "hospital",
                "doctor", "health", "medicine", "disease",
            ],
        ),
        (
            "Crime",
            [
                "murder", "theft", "arrest", "charged",
                "police", "fraud", "assault", "killed",
            ],
        ),
        (
            "Sports",
            [
                "cricket", "football", "basketball", "wnba",
                "fifa", "olympics", "match", "tournament",
            ],
        ),
        (
            "Science",
            [
                "space", "satellite", "cosmonaut",
                "astronaut", "scientist", "research",
            ],
        ),
        (
            "Environment",
            [
                "hurricane", "storm", "climate", "solar",
                "renewable", "emissions", "wildlife",
                "pollution", "environment",
            ],
        ),
        (
            "World",
            [
                "united nations", "un ", "russia", "ukraine",
                "diplomacy", "international", "foreign affairs",
            ],
        ),
        (
            "Technology",
            [
                "artificial intelligence", " ai ", "software",
                "cybersecurity", "robot", "railway technology",
                "smartphone", "computer",
            ],
        ),
        (
            "Entertainment",
            [
                "movie", "film", "actor", "music",
                "celebrity", "concert", "comedy",
                "funny tweets", "television",
            ],
        ),
        (
            "Politics",
            [
                "election", "government", "minister",
                "parliament", "policy", "president",
            ],
        ),
        (
            "Business",
            [
                "stock market", "shares", "finance",
                "bank", "company earnings", "economy",
            ],
        ),
        (
            "Education",
            [
                "school", "university", "exam",
                "student", "education",
            ],
        ),
        (
            "Lifestyle",
            [
                "travel", "fashion", "recipe",
                "food", "parenting",
            ],
        ),
        (
            "Local",
            [
                "community", "municipal",
                "local council", "civic",
            ],
        ),
    ]

    for category, keywords in keyword_rules:
        if any(keyword in lower_text for keyword in keywords):
            return category

    return "Uncategorized"


def normalize_main_category(
    model_category: Any,
    title: str,
    content: str,
) -> str:
    """Ensure Ollama returns one approved broad category."""
    category = clean_text(model_category)
    normalized = category.lower()

    for allowed_category in MAIN_CATEGORIES:
        if normalized == allowed_category.lower():
            return allowed_category

    if normalized in CATEGORY_ALIASES:
        return CATEGORY_ALIASES[normalized]

    return infer_category_from_keywords(f"{title} {content}")


def apply_topic_priority(
    main_category: str,
    title: str,
    content: str,
) -> tuple[str, bool]:
    """Correct only obvious category conflicts."""
    text = f"{title} {content}".lower()

    priority_rules = [
        (
            "Health",
            [
                "covid", "vaccine", "booster", "hospital",
                "doctor", "medicine", "disease",
            ],
        ),
        (
            "Crime",
            [
                "murder", "arrest", "charged", "assault",
                "police investigation", "theft", "fraud",
            ],
        ),
        (
            "Sports",
            [
                "cricket", "football", "basketball", "wnba",
                "fifa", "olympics", "sports tournament",
            ],
        ),
        (
            "Science",
            [
                "cosmonaut", "astronaut", "space station",
                "satellite", "scientific research",
            ],
        ),
        (
            "Environment",
            [
                "hurricane", "storm", "climate change",
                "renewable energy", "solar power",
                "wildlife", "pollution",
            ],
        ),
        (
            "World",
            [
                "united nations", "un charter", "russian war",
                "russia", "ukraine", "international diplomacy",
                "foreign affairs",
            ],
        ),
    ]

    for expected_category, keywords in priority_rules:
        if any(keyword in text for keyword in keywords):
            return expected_category, expected_category != main_category

    return main_category, False


def classify_article(title: Any, article_text: Any) -> dict[str, Any]:
    """Classify one article using controlled AI and safety rules."""
    clean_title = clean_text(title)
    clean_article = clean_text(article_text)

    if not clean_title and not clean_article:
        return {
            "main_category": "Uncategorized",
            "subcategory": "Empty Article",
            "tags": [],
            "summary": "No article text was provided.",
            "language": "Unknown",
            "confidence": 0.0,
        }

    prompt = f"""
You are a precise global-news classification system.

Classify the article into exactly ONE main category:

Politics
Business
Technology
Sports
Health
Entertainment
Science
Crime
Education
Lifestyle
Environment
World
Local
Uncategorized

Category guide:
- Politics: Elections, Government, Policy
- Business: Finance, Stock Market, Economy
- Technology: AI, Railway Technology, Gadgets, Cybersecurity
- Sports: Cricket, Football, Basketball, Olympics
- Health: Medicine, Vaccines, Nutrition
- Entertainment: Movies, Music, Celebrities, Comedy
- Science: Space, Research, Astronomy
- Crime: Theft, Murder, Cybercrime, Assault
- Education: Schools, Universities, Exams
- Lifestyle: Travel, Food, Fashion, Parenting
- Environment: Climate, Hurricanes, Renewable Energy, Wildlife
- World: International Affairs, Diplomacy, Wars
- Local: Community News, Civic Issues
- Uncategorized: use ONLY when no suitable category fits.

Rules:
- COVID or vaccines = Health.
- Arrests, assaults, murder, fraud, or police investigations = Crime.
- Cricket, football, basketball, WNBA, FIFA, Olympics = Sports.
- Cosmonauts, satellites, space, or scientific discovery = Science.
- Hurricanes, storms, climate, solar power, or pollution = Environment.
- UN, Russia/Ukraine war, diplomacy, or foreign affairs = World.
- Use Politics only for government, elections, policy, ministers, laws,
  presidents, or political decisions.
- Do not use Politics merely because an article is from the United States.
Summary Rules:
- Do NOT repeat the title.
- Use the article content.
- Write 2-3 informative sentences.
- Focus on the main event.
- Keep the summary under 60 words.

Return ONLY valid JSON:

{{
  "main_category": "one allowed category",
  "subcategory": "specific topic",
  "tags": ["tag 1", "tag 2", "tag 3"],
  "summary": "Write a clear 2-3 sentence summary explaining the key facts of the article. Do NOT repeat or copy the title. Mention the important event, people or place involved, and the outcome.",
  "language": "English, Tamil, Hindi, or another detected language",
  "confidence": 0.0
}}

TITLE:
{clean_title[:500]}

ARTICLE:
{clean_article[:MAX_ARTICLE_CHARACTERS]}
"""

    response = ollama.chat(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": prompt}],
        format="json",
        options={"temperature": 0},
    )

    result = json.loads(response["message"]["content"])

    model_category = normalize_main_category(
        result.get("main_category"),
        clean_title,
        clean_article,
    )

    main_category, was_adjusted = apply_topic_priority(
        model_category,
        clean_title,
        clean_article,
    )

    try:
        confidence = float(result.get("confidence", 0.0))
    except (TypeError, ValueError):
        confidence = 0.0

    # Small local models may return 0 after a valid classification.
    if confidence <= 0 and main_category != "Uncategorized":
        confidence = 0.70

    # Python-corrected categories should not show more than 80% confidence.
    if was_adjusted:
        confidence = min(confidence, 0.80)

    return {
        "main_category": main_category,
        "subcategory": clean_text(result.get("subcategory")) or "General",
        "tags": clean_tags(result.get("tags")),
        "summary": clean_text(result.get("summary")) or "No summary generated.",
        "language": clean_text(result.get("language")) or "Unknown",
        "confidence": max(0.0, min(1.0, confidence)),
    }