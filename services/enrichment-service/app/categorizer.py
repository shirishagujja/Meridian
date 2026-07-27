import logging

import redis

from app.config import settings

logger = logging.getLogger(__name__)

_redis = redis.Redis.from_url(settings.redis_url, decode_responses=True, socket_connect_timeout=0.5)
_AI_CACHE_TTL_SECONDS = 30 * 24 * 60 * 60  # merchants rarely change category

_RULES: dict[str, list[str]] = {
    "Food & Dining": ["starbucks", "chipotle", "mcdonald", "kfc", "coffee", "restaurant", "doordash",
                       "ubereats", "uber eats", "grubhub", "cafe", "pizza", "bar & grill"],
    "Transportation": ["uber", "lyft", "shell", "chevron", "exxon", "gas station", "parking",
                        "transit", "metro", "airline", "delta air"],
    "Housing": ["rent", "mortgage", "landlord", "property management"],
    "Entertainment": ["netflix", "spotify", "hulu", "disney+", "cinema", "movie theater",
                       "steam", "playstation", "xbox"],
    "Bills & Utilities": ["electric", "water utility", "internet service", "comcast", "at&t",
                           "verizon", "t-mobile", "utility co", "automatic payment"],
    "Health": ["cvs", "walgreens", "pharmacy", "medical", "dental", "clinic", "hospital"],
    "Shopping": ["amazon", "target", "walmart", "best buy", "ebay", "etsy", "shop"],
    "Income": ["payroll", "salary", "direct deposit", "intrst pymnt", "interest payment",
               "gusto", "ach electronic credit"],
    "Transfer": ["transfer to", "transfer from", "zelle", "venmo", "credit card", "card payment"],
    "Savings & Investments": ["vanguard", "fidelity", "401k", "ira contribution", "robinhood",
                               "cd deposit"],
}

_RULES_LOWER: dict[str, list[str]] = {name: [kw.lower() for kw in keywords] for name, keywords in _RULES.items()}


def categorize_by_rules(merchant_name: str) -> str | None:
    """Returns a category name, or None if no rule matched (a genuine
    'ambiguous merchant' signal — see categorize_with_ai_fallback)."""
    lowered = merchant_name.lower()
    for category_name, keywords in _RULES_LOWER.items():
        if any(keyword in lowered for keyword in keywords):
            return category_name
    return None


def categorize_with_ai_fallback(merchant_name: str) -> str | None:
    """Only called when the rules engine has no match. Never authoritative
    on its own scoring/decisioning elsewhere in the system — just a
    classifier over a fixed, known taxonomy. Returns None (leaving the
    transaction uncategorized) if OpenAI isn't configured or the call fails,
    rather than guessing."""
    rule_match = categorize_by_rules(merchant_name)
    if rule_match is not None:
        return rule_match

    if not settings.openai_api_key:
        return None

    cache_key = f"ai_category:{merchant_name.lower().strip()}"
    try:
        cached = _redis.get(cache_key)
        if cached is not None:
            return cached
    except redis.RedisError:
        cached = None

    try:
        from openai import OpenAI

        client = OpenAI(api_key=settings.openai_api_key)
        taxonomy = list(_RULES.keys()) + ["Other"]
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Classify a bank transaction merchant name into exactly one of these "
                        f"categories: {', '.join(taxonomy)}. Respond with only the category name, "
                        "nothing else."
                    ),
                },
                {"role": "user", "content": merchant_name},
            ],
            max_tokens=10,
            temperature=0,
        )
        answer = (response.choices[0].message.content or "").strip()
        result = answer if answer in taxonomy else None
        if result is not None:
            try:
                _redis.set(cache_key, result, ex=_AI_CACHE_TTL_SECONDS)
            except redis.RedisError:
                pass
        return result
    except Exception:
        logger.exception("OpenAI categorization fallback failed for merchant=%r", merchant_name)
        return None
