import os
import sqlite3

from engine.command import speak, takecommand
from engine.config import ASSISTANT_NAME
from engine.db import DB_PATH
from engine.browser_search import build_search_url, open_browser


_connection = sqlite3.connect(DB_PATH)
_cursor = _connection.cursor()


def open_command(query):
    query = query.replace(ASSISTANT_NAME, "").replace("open", "").strip()
    app_name = query

    if not app_name:
        return

    try:
        _cursor.execute(
            "SELECT path FROM sys_command WHERE name IN (?)",
            (app_name,),
        )
        results = _cursor.fetchall()

        if results:
            speak("Opening " + query)
            os.startfile(results[0][0])
            return

        _cursor.execute(
            "SELECT url FROM web_command WHERE name IN (?)",
            (app_name,),
        )
        results = _cursor.fetchall()

        if results:
            speak("Opening " + query)
            os.startfile(results[0][0])
            return

        speak("Opening " + query)
        try:
            os.system("start " + app_name)
        except Exception:
            speak("Not found")
    except Exception as error:
        speak("Something went wrong")
        print("Error:", error)


def open_browser_and_search(browser):
    try:
        open_browser(browser)
    except (FileNotFoundError, OSError, ValueError) as error:
        print("Browser launch error:", error)
        speak(str(error))
        return

    speak("What would you like to search for?")
    search_query = takecommand()
    if not search_query.strip():
        speak("I didn't catch what you want to search for.")
        return

    try:
        open_browser(browser, build_search_url(browser, search_query))
    except (FileNotFoundError, OSError, ValueError) as error:
        print("Browser search error:", error)
        speak(f"I couldn't search for that in {browser}. {error}")
