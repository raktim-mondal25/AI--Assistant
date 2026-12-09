import re
from urllib.parse import urlencode


def is_open_youtube_request(query, assistant_name=""):
    normalized_query = query.casefold().strip()
    if assistant_name:
        normalized_query = re.sub(
            rf"\b{re.escape(assistant_name.casefold())}\b",
            "",
            normalized_query,
        )
    normalized_query = re.sub(r"[?.!,]", "", normalized_query).strip()
    return bool(re.fullmatch(r"open\s+youtube(?:\s+video)?", normalized_query))


def parse_youtube_follow_up(response):
    normalized_response = response.strip().strip("?.!,")
    patterns = {
        "play": r"^play\s+(.+?)(?:\s+on\s+youtube)?[?.!,]*$",
        "search": r"^(?:search(?:\s+for)?|look\s+for|find)\s+(.+?)(?:\s+on\s+youtube)?[?.!,]*$",
    }

    for action, pattern in patterns.items():
        match = re.fullmatch(pattern, normalized_response, re.IGNORECASE)
        if match:
            item = match.group(1).strip()
            if item:
                return action, item
    return None


def build_youtube_search_url(query):
    return "https://www.youtube.com/results?" + urlencode({"search_query": query})
