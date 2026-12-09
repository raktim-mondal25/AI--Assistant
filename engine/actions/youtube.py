import webbrowser

import pywhatkit as kit

from engine.actions.applications import open_command
from engine.command import speak, takecommand
from engine.helper import extract_yt_term
from engine.youtube_search import build_youtube_search_url, parse_youtube_follow_up


def play_youtube(query):
    search_term = extract_yt_term(query)
    if not search_term:
        speak("I couldn't identify what to play on YouTube.")
        return
    speak("Playing " + search_term + " on YouTube")
    kit.playonyt(search_term)


def open_youtube_and_search(query):
    open_command(query)
    prompt = (
        "What would you like to see? Say play followed by a title, "
        "or search for something. Say cancel to stop."
    )
    speak(prompt)

    while True:
        response = takecommand()
        if not response.strip():
            speak("I didn't catch that. " + prompt)
            continue

        if response.strip().casefold() in {"cancel", "stop", "never mind"}:
            speak("Okay, cancelled.")
            return

        follow_up = parse_youtube_follow_up(response)
        if follow_up:
            break

        speak(
            "Please say play followed by a title, or search for something. "
            "Say cancel to stop."
        )

    action, item = follow_up
    if action == "play":
        play_youtube(f"play {item} on youtube")
        return

    try:
        if not webbrowser.open(build_youtube_search_url(item)):
            speak("I couldn't open YouTube search results.")
    except OSError as error:
        print("YouTube search error:", error)
        speak("I couldn't open YouTube search results.")
