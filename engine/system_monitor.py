import eel
import psutil
from gevent.event import Event
from plyer import notification

from engine.command import speak
from engine.speech import speak_with_windows as _speak_with_windows


LOW_BATTERY_THRESHOLD = 25
FULL_BATTERY_THRESHOLD = 100
CHECK_INTERVAL_SECONDS = 60


class BatteryMonitor:
    def __init__(self, battery_provider=None, notifier=None, speaker=None):
        self._battery_provider = battery_provider or psutil.sensors_battery
        self._notifier = notifier or notification.notify
        self._speaker = speaker or _speak_with_windows
        self._stop_event = Event()
        self._worker = None
        self._low_alerted = False
        self._full_alerted = False

    def start(self):
        if self._worker is not None and not self._worker.dead:
            return

        self._stop_event.clear()
        self._worker = eel.spawn(self._run)

    def stop(self):
        self._stop_event.set()
        if self._worker is not None:
            self._worker.join(timeout=2)

    def check_once(self):
        battery = self._battery_provider()
        if battery is None:
            return

        percent = int(battery.percent)
        plugged_in = battery.power_plugged

        if percent > LOW_BATTERY_THRESHOLD:
            self._low_alerted = False
        elif percent <= LOW_BATTERY_THRESHOLD and not plugged_in and not self._low_alerted:
            self._notify(
                "Low battery",
                f"Battery is at {percent}%.",
                f"Battery is at {percent}%. Please charge your laptop.",
            )
            self._low_alerted = True

        if percent < FULL_BATTERY_THRESHOLD:
            self._full_alerted = False
        elif plugged_in and not self._full_alerted:
            self._notify(
                "Battery fully charged",
                "Battery is at 100%.",
                "Battery is at 100%. You can unplug your laptop.",
            )
            self._full_alerted = True

    def _notify(self, title, message, spoken_message):
        try:
            self._notifier(title=title, message=message, app_name="Friday", timeout=10)
        except Exception as error:
            print("Battery notification error:", error)

        try:
            self._speaker(spoken_message)
        except Exception as error:
            print("Battery speech error:", error)
            if self._speaker is not speak:
                speak(spoken_message)

    def _run(self):
        while not self._stop_event.is_set():
            try:
                self.check_once()
            except Exception as error:
                print("Battery monitor error:", error)
            self._stop_event.wait(timeout=CHECK_INTERVAL_SECONDS)