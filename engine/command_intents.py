import re


_CALL_MATCH = re.compile(r"\b(?:(?:phone|voice|audio)\s+)?call\b")
_CALL_ACTION_PREFIX = re.compile(
    r"\b(?:make|place|start|initiate|dial|please|friday)\b"
)
_CONTACT_COMMAND_WORDS = {
    "make",
    "a",
    "an",
    "to",
    "on",
    "phone",
    "voice",
    "audio",
    "call",
    "send",
    "message",
    "whatsapp",
    "wahtsapp",
    "video",
}


def clean_contact_query(query, assistant_name):
    words_to_remove = _CONTACT_COMMAND_WORDS | {assistant_name.casefold()}
    return " ".join(
        word for word in query.split() if word.casefold() not in words_to_remove
    ).strip().casefold()


def is_voice_call_request(query):
    normalized_query = query.casefold()
    if "video call" in normalized_query:
        return False

    call_match = _CALL_MATCH.search(normalized_query)
    if call_match is None:
        return False

    prefix = normalized_query[:call_match.start()].strip()
    return not prefix or bool(_CALL_ACTION_PREFIX.search(prefix))


def is_video_call_request(query):
    return "video call" in query.casefold()


def is_call_request(query):
    return is_voice_call_request(query) or is_video_call_request(query)
