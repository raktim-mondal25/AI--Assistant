import os
import eel
import threading
from plyer import notification

from engine.actions.hotword import (
    consume_hotword_request,
    finish_hotword_command,
    hotword,
)
from engine.actions.ui import play_assistant_sound
from engine.command import speak
from engine.email_monitor import GmailNotificationMonitor
from engine.system_monitor import BatteryMonitor
from engine.whatsapp_monitor import WhatsAppNotificationMonitor

_hotword_thread = None
_hotword_thread_lock = threading.Lock()


def _start_hotword_listener():
    global _hotword_thread

    with _hotword_thread_lock:
        if _hotword_thread is None or not _hotword_thread.is_alive():
            _hotword_thread = threading.Thread(
                target=hotword,
                name="FridayHotwordListener",
                daemon=True,
            )
            _hotword_thread.start()


def _dispatch_hotword_requests():
    while True:
        if consume_hotword_request():
            try:
                activated = eel.activateHotword()()
            except Exception as error:
                print("Hotword activation error:", error)
                activated = False

            if not activated:
                finish_hotword_command()
        eel.sleep(0.1)


@eel.expose
def assistant_ready():
    _start_hotword_listener()
    eel.spawn(_dispatch_hotword_requests)

    try:
        notification.notify(
            title="Friday",
            message="Friday is ready.",
            app_name="Friday",
            timeout=10,
        )
    except Exception as error:
        print("Friday startup notification error:", error)

    speak("Welcome back. Feel free to tell me what I could do for you.")


@eel.expose
def hotword_command_finished():
    finish_hotword_command()


def start():
    eel.init("www")

    play_assistant_sound()
    battery_monitor = BatteryMonitor()
    whatsapp_monitor = WhatsAppNotificationMonitor()
    gmail_monitor = GmailNotificationMonitor()
    battery_monitor.start()
    whatsapp_monitor.start()
    gmail_monitor.start()
    try:
        os.system('start msedge.exe --app="http://localhost:8000/index.html"')
        eel.start('index.html', mode=None, host='localhost', block=True)
    finally:
        gmail_monitor.stop()
        whatsapp_monitor.stop()
        battery_monitor.stop()