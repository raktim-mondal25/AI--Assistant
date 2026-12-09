import speech_recognition as sr
import eel
import time
import threading
import queue
from engine.speech import speak_with_windows


def ui(func, *args):
    eel.spawn(func, *args)


# Shared queue keeps spoken prompts from overlapping.
speech_requests = queue.Queue()
speech_ready = threading.Event()


# Background speech worker serializes assistant audio output.
def _speech_worker():
    speech_ready.set()
    while True:
        text, completed = speech_requests.get()
        try:
            speak_with_windows(text)
        except Exception as error:
            print("Speak error:", error)
        finally:
            completed.set()
            speech_requests.task_done()


threading.Thread(target=_speech_worker, daemon=True).start()

# --- GLOBAL SPEECH OBJECTS ---
# Recognizer objects used by Friday to listen to user input.
# This handles microphone access and Google speech conversion.
recognizer = sr.Recognizer()
mic = sr.Microphone()

# Speaks text to the user and updates the UI text area.
# It also keeps the speech queue from breaking when the message is
# already being handled as a special success notification.
def speak(text):
    try:
        print("Speaking:", text)
        eel.DisplayMessage(text)
        ui(eel.receiverText,text)
    except Exception as e:
        print("Speech display error:", e)

    normalized_text = text.casefold()
    if (normalized_text.startswith("playing ") and normalized_text.endswith(" on youtube")) or normalized_text.startswith("message sent successfully to "):
        return

    if not speech_ready.wait(timeout=10):
        print("Speech worker did not initialize")
        return
    completed = threading.Event()
    speech_requests.put((text, completed))
    completed.wait()
    time.sleep(0.3)


# Captures voice input from the microphone.
# This is the main listening function used by Friday between commands.
def takecommand():
    global recognizer, mic

    try:
        with mic as source:
            print("Listening....")
            eel.DisplayMessage("Listening....")

            recognizer.pause_threshold = 1
            recognizer.adjust_for_ambient_noise(source, duration=0.5)

            audio = recognizer.listen(source, timeout=5, phrase_time_limit=6)

        print("Recognizing....")
        eel.DisplayMessage("Recognizing....")

        query = recognizer.recognize_google(audio, language='en-in')
        print("User said:", query)
        eel.DisplayMessage(query)

        return query.lower()

    except sr.WaitTimeoutError:
        return ""
    except sr.UnknownValueError:
        return ""
    except Exception as e:
        print("Mic error:", e)
        return ""


# Exposed Eel entry point for the browser UI.
# This is called when the page wants to start processing voice commands.
@eel.expose
def allCommands(message=1):
    _allCommandsWorker(message)
    return "done"


# Main command dispatcher.
# It decides whether the user asked to open an app, search YouTube, send a message,
# place a call, or ask a general question to Gemini.
def _allCommandsWorker(message=1):
    from engine.assistant.router import dispatch_command

    dispatch_command(message)