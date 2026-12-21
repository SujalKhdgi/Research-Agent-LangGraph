import json
import re


def parse_json_response(text: str, default: dict | None = None) -> dict:
    cleaned = text.strip()
    match = re.search(r"```(?:json)?\s*(.*?)\s*```", cleaned, re.DOTALL)
    if match:
        cleaned = match.group(1)
    try:
        return json.loads(cleaned)
    except (json.JSONDecodeError, TypeError):
        return default if default is not None else {}


def deduplicate_by_url(items: list[dict]) -> list[dict]:
    unique_items = []
    seen_urls = set()
    for item in items:
        url = item.get("url")
        if url and url not in seen_urls:
            seen_urls.add(url)
            unique_items.append(item)
    return unique_items