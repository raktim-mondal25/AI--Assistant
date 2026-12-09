import os
import sqlite3

from engine.command import speak
from engine.command_intents import clean_contact_query
from engine.config import ASSISTANT_NAME
from engine.db import DB_PATH
from engine.whatsapp_control import open_whatsapp_action
from engine.whatsapp_monitor import (
    suppress_whatsapp_notifications_during_outgoing_action,
)


_connection = sqlite3.connect(DB_PATH)
_cursor = _connection.cursor()


def find_contact(query):
    try:
        query = clean_contact_query(query, ASSISTANT_NAME)
        _cursor.execute(
            "SELECT mobile_no FROM contacts_table "
            "WHERE LOWER(name) LIKE ? OR LOWER(name) LIKE ?",
            ("%" + query + "%", query + "%"),
        )
        results = _cursor.fetchall()
        print(results[0][0])
        mobile_number = str(results[0][0])
        if not mobile_number.startswith("+91"):
            mobile_number = "+91" + mobile_number

        return mobile_number, query
    except Exception:
        speak("not exist in contacts")
        return 0, 0


def whatsapp(mobile_no, message, flag, name):
    if flag == "message":
        assistant_message = "message sent successfully to " + name
    elif flag == "call":
        assistant_message = "calling " + name
    elif flag == "video call":
        assistant_message = "starting video call with " + name
    else:
        raise ValueError(f"Unsupported WhatsApp action: {flag}")

    try:
        with suppress_whatsapp_notifications_during_outgoing_action():
            open_whatsapp_action(mobile_no, flag, message)
    except (OSError, RuntimeError, ValueError) as error:
        print("WhatsApp action error:", error)
        speak(f"I couldn't complete the WhatsApp {flag} with {name}. {error}")
        return

    speak(assistant_message)


def make_call(name, mobile_no):
    mobile_no = mobile_no.replace(" ", "")
    speak("Calling " + name)
    command = "adb shell am start -a android.intent.action.CALL -d tel:" + mobile_no
    os.system(command)


def send_message(message, mobile_no, name):
    from engine.helper import adbInput, replace_spaces_with_percent, tapEvents

    message = replace_spaces_with_percent(message)
    mobile_no = replace_spaces_with_percent(mobile_no)
    speak("Sending message")
    tapEvents(345.0, 2206.5)
    tapEvents(920.7, 2177.1)
    adbInput(mobile_no)
    tapEvents(286.7, 737.5)
    tapEvents(245.0, 2242.0)
    adbInput(message)
    tapEvents(978.5, 1413.5)
    speak("Message sent successfully to " + name)
