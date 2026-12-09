from engine import command as command_io
from engine.browser_search import identify_browser_open_request
from engine.command_intents import is_call_request, is_voice_call_request
from engine.config import ASSISTANT_NAME
from engine.youtube_search import is_open_youtube_request


def dispatch_command(message=1):
    if message == 1:
        query = command_io.takecommand()
        print(query)
        command_io.ui(command_io.eel.senderText, query)
    else:
        query = message
        command_io.ui(command_io.eel.senderText, query)

    if not query.strip():
        command_io.speak("Sorry, I didn't catch that. Please try again.")
        return

    try:
        browser = identify_browser_open_request(query, ASSISTANT_NAME)
        if is_open_youtube_request(query, ASSISTANT_NAME):
            from engine.actions.youtube import open_youtube_and_search

            open_youtube_and_search(query)
        elif browser:
            from engine.actions.applications import open_browser_and_search

            open_browser_and_search(browser)
        elif "open" in query:
            from engine.actions.applications import open_command

            open_command(query)
        elif "on youtube" in query:
            from engine.actions.youtube import play_youtube

            play_youtube(query)
        elif "send message" in query or is_call_request(query):
            from engine.actions.contacts import (
                find_contact,
                make_call,
                send_message,
                whatsapp,
            )

            contact_no, name = find_contact(query)
            if contact_no != 0:
                command_io.speak("Which mode you want to use whatsapp or mobile")
                preference = command_io.takecommand()
                print(preference)

                if "mobile" in preference:
                    if "send message" in query or "send sms" in query:
                        command_io.speak("What message to send")
                        message = command_io.takecommand()
                        send_message(message, contact_no, name)
                    elif is_voice_call_request(query):
                        make_call(name, contact_no)
                    else:
                        command_io.speak("Please try again")

                elif "whatsapp" in preference:
                    message = ""
                    if "send message" in query:
                        message = "message"
                        command_io.speak("What message to send")
                        query = command_io.takecommand()
                    elif is_voice_call_request(query):
                        message = "call"
                    else:
                        message = "video call"
                    whatsapp(contact_no, query, message, name)
        else:
            from engine.actions.gemini import geminai

            geminai(query)
    except Exception as error:
        print("Command error:", error)
