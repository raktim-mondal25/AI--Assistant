import re
import threading
from dataclasses import dataclass

from engine.command import speak
from engine.whatsapp_monitor import (
    ADB_COMMAND_TIMEOUT_SECONDS,
    POLL_INTERVAL_SECONDS,
    read_notification_dump,
)


GMAIL_PACKAGE = "com.google.android.gm"
EMAIL_ARRIVAL_ANNOUNCEMENT = "You have received a new email."
_RECORD_START = re.compile(r"^\s*NotificationRecord(?:\(|\[)")


@dataclass(frozen=True)
class GmailNotification:
    key: str
    fingerprint: tuple


def parse_gmail_notifications(notification_dump):
    notifications = []
    current_section = []

    def append_gmail_notification(section_lines):
        if not section_lines:
            return

        header = section_lines[0]
        package_match = re.search(r"\bpkg=([A-Za-z0-9_.]+)", header)
        if not package_match or package_match.group(1) != GMAIL_PACKAGE:
            return

        key_match = re.search(r"(?m)^\s*key=(.+)$", "\n".join(section_lines))
        post_time_match = re.search(r"\bpostTime=(\d+)", header)
        if key_match:
            key = key_match.group(1).strip()
        else:
            notification_id = re.search(r"\bid=(\d+)", header)
            key = f"{GMAIL_PACKAGE}:{notification_id.group(1) if notification_id else header}"

        notifications.append(
            GmailNotification(
                key=key,
                fingerprint=(post_time_match.group(1) if post_time_match else "",),
            )
        )

    for line in notification_dump.splitlines():
        if _RECORD_START.match(line):
            append_gmail_notification(current_section)
            current_section = [line]
        elif current_section:
            current_section.append(line)
    append_gmail_notification(current_section)
    return notifications


class GmailNotificationMonitor:
    def __init__(
        self,
        snapshot_provider=None,
        speaker=None,
        poll_interval=POLL_INTERVAL_SECONDS,
    ):
        self._snapshot_provider = snapshot_provider or read_notification_dump
        self._speaker = speaker or speak
        self._poll_interval = poll_interval
        self._stop_event = threading.Event()
        self._worker = None
        self._initialized = False
        self._active_notifications = {}

    def start(self):
        if self._worker is not None and self._worker.is_alive():
            return

        self._stop_event.clear()
        self._worker = threading.Thread(
            target=self._run,
            name="gmail-notification-monitor",
            daemon=True,
        )
        self._worker.start()

    def stop(self):
        self._stop_event.set()
        if self._worker is not None:
            self._worker.join(timeout=ADB_COMMAND_TIMEOUT_SECONDS + 1)

    def check_once(self):
        notifications = parse_gmail_notifications(self._snapshot_provider())
        current_notifications = {
            item.key: item.fingerprint for item in notifications
        }

        if not self._initialized:
            self._active_notifications = current_notifications
            self._initialized = True
            return

        has_new_notification = any(
            self._active_notifications.get(item.key) != item.fingerprint
            for item in notifications
        )
        self._active_notifications = current_notifications

        if has_new_notification:
            try:
                self._speaker(EMAIL_ARRIVAL_ANNOUNCEMENT)
            except Exception as error:
                print("Gmail alert speech error:", error)

    def _run(self):
        last_error = None
        while not self._stop_event.is_set():
            try:
                self.check_once()
                if last_error is not None:
                    print("Gmail notification monitor reconnected to the phone.")
                    last_error = None
            except Exception as error:
                error_message = str(error)
                if error_message != last_error:
                    print("Gmail notification monitor error:", error)
                    last_error = error_message
            self._stop_event.wait(self._poll_interval)
