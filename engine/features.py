"""Compatibility exports for actions now organized under :mod:`engine.actions`."""

from engine.actions.applications import (
    open_browser_and_search as openBrowserAndSearch,
    open_command as openCommand,
)
from engine.actions.contacts import (
    find_contact as findContact,
    make_call as makecall,
    send_message as sendMessage,
    whatsapp as whatsApp,
)
from engine.actions.gemini import geminai
from engine.actions.hotword import (
    consume_hotword_request,
    finish_hotword_command,
    hotword,
)
from engine.actions.ui import play_assistant_sound as playAssistantSound
from engine.actions.youtube import (
    open_youtube_and_search as openYoutubeAndSearch,
    play_youtube as PlayYoutube,
)

__all__ = [
    "PlayYoutube",
    "consume_hotword_request",
    "findContact",
    "finish_hotword_command",
    "geminai",
    "hotword",
    "makecall",
    "openBrowserAndSearch",
    "openCommand",
    "openYoutubeAndSearch",
    "playAssistantSound",
    "sendMessage",
    "whatsApp",
]
