import os
import re
import subprocess
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass


POLL_INTERVAL_SECONDS = 5
ADB_COMMAND_TIMEOUT_SECONDS = 15
OUTGOING_ACTION_SUPPRESSION_SECONDS = 10
ADB_DEVICE_ENV = "FRIDAY_ADB_DEVICE"
WHATSAPP_PACKAGES = {"com.whatsapp", "com.whatsapp.w4b"}
_suppression_lock = threading.Lock()
_outgoing_action_count = 0
_suppression_until = 0.0

_RECORD_START = re.compile(r"^\s*NotificationRecord(?:\(|\[)")
_PHONE_NUMBER = re.compile(r"\+?\d[\d\s().-]{5,}\d")
_GENERIC_TITLES = {
    "whatsapp",
    "whatsapp business",
    "new message",
    "1 new message",
}


@dataclass(frozen=True)
class WhatsAppNotification:
    key: str
    fingerprint: tuple
    announcement: str


@contextmanager
def suppress_whatsapp_notifications_during_outgoing_action(
    grace_seconds=OUTGOING_ACTION_SUPPRESSION_SECONDS,
):
    global _outgoing_action_count, _suppression_until

    with _suppression_lock:
        _outgoing_action_count += 1

    try:
        yield
    finally:
        with _suppression_lock:
            _outgoing_action_count -= 1
            _suppression_until = max(
                _suppression_until,
                time.monotonic() + grace_seconds,
            )


def _outgoing_action_is_active():
    with _suppression_lock:
        return (
            _outgoing_action_count > 0
            or time.monotonic() < _suppression_until
        )


def _extra(section, name):
    pattern = re.compile(
        rf"android\.{re.escape(name)}=(.*?)(?=,\s*android\.[\w.]+=|[}}\r\n]|$)",
        re.DOTALL,
    )
    match = pattern.search(section)
    if not match:
        return ""
    return match.group(1).strip().strip('"')


def _is_phone_number(value):
    return bool(value and _PHONE_NUMBER.fullmatch(value.strip()))


def _identity_from_text(text):
    if not text:
        return ""
    prefix_match = re.match(r"^\s*([^:\n]{1,64}):", text)
    if prefix_match:
        prefix = prefix_match.group(1).strip()
        if prefix and prefix.casefold() not in _GENERIC_TITLES:
            return prefix

    number_match = re.match(
        r"^\s*(?:from\s+)?(\+?\d[\d\s().-]{5,}\d)(?=\s|:|$)",
        text,
        re.IGNORECASE,
    )
    return number_match.group(1).strip() if number_match else ""


def _clean_display_name(value):
    return re.sub(r"^string\s+", "", value.strip(), count=1, flags=re.IGNORECASE)


def _announcement(section, title, text, sub_text, conversation_title):
    title = _clean_display_name(title)
    sub_text = _clean_display_name(sub_text)
    conversation_title = _clean_display_name(conversation_title)
    is_group = _extra(section, "isGroupConversation").casefold() == "true"
    if is_group or conversation_title:
        group_name = conversation_title or title
        if group_name and group_name.casefold() not in _GENERIC_TITLES:
            return f"A WhatsApp message has arrived in the {group_name} group."

    sender = title
    if not sender or sender.casefold() in _GENERIC_TITLES:
        sender = sub_text if sub_text and sub_text.casefold() not in _GENERIC_TITLES else ""
    if not sender or sender.casefold() in _GENERIC_TITLES:
        sender = _identity_from_text(text)

    if sender:
        if _is_phone_number(sender):
            sender = re.sub(r"\s+", " ", sender).strip()
        return f"A WhatsApp message has arrived from {sender}."

    return "A WhatsApp message has arrived, but the sender is not shown in the notification."


def parse_whatsapp_notifications(notification_dump):
    sections = []
    current_section = []
    for line in notification_dump.splitlines():
        if _RECORD_START.match(line):
            if current_section:
                sections.append("\n".join(current_section))
            current_section = [line]
        elif current_section:
            current_section.append(line)
    if current_section:
        sections.append("\n".join(current_section))

    notifications = []
    for section in sections:
        package_match = re.search(r"\bpkg=([A-Za-z0-9_.]+)", section)
        if not package_match or package_match.group(1) not in WHATSAPP_PACKAGES:
            continue

        title = _extra(section, "title")
        text = _extra(section, "text")
        sub_text = _extra(section, "subText")
        conversation_title = _extra(section, "conversationTitle")
        record_key_match = re.search(r"(?m)^\s*key=(.+)$", section)
        key = record_key_match.group(1).strip() if record_key_match else (
            f"{package_match.group(1)}:{title}"
        )
        post_time_match = re.search(r"\bpostTime=(\d+)", section)
        post_time = post_time_match.group(1) if post_time_match else ""

        notifications.append(
            WhatsAppNotification(
                key=key,
                fingerprint=(
                    title,
                    text,
                    sub_text,
                    conversation_title,
                    _extra(section, "isGroupConversation"),
                    post_time,
                ),
                announcement=_announcement(
                    section, title, text, sub_text, conversation_title
                ),
            )
        )
    return notifications


def _choose_adb_device(devices, preferred_device=""):
    if preferred_device:
        if preferred_device not in devices:
            raise RuntimeError(
                f"{ADB_DEVICE_ENV}={preferred_device!r} is not an authorized "
                f"connected device. Connected devices: {', '.join(devices) or 'none'}."
            )
        return preferred_device

    if len(devices) == 1:
        return devices[0]
    if not devices:
        raise RuntimeError(
            "No authorized Android devices found. Connect the phone with ADB "
            "and check `adb devices`."
        )

    wireless_devices = [device for device in devices if re.search(r":\d+$", device)]
    if len(wireless_devices) == 1:
        return wireless_devices[0]

    raise RuntimeError(
        "Multiple Android devices are connected. Set "
        f"{ADB_DEVICE_ENV} to the serial shown by `adb devices` to choose one. "
        f"Connected devices: {', '.join(devices)}."
    )


def _select_adb_device():
    result = subprocess.run(
        ["adb", "devices"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=ADB_COMMAND_TIMEOUT_SECONDS,
        check=False,
    )
    if result.returncode:
        details = result.stderr.strip() or f"ADB exited with code {result.returncode}"
        raise RuntimeError(details)

    devices = []
    for line in result.stdout.splitlines():
        fields = line.split()
        if len(fields) >= 2 and fields[1] == "device":
            devices.append(fields[0])

    return _choose_adb_device(
        devices,
        os.environ.get(ADB_DEVICE_ENV, "").strip(),
    )


def read_notification_dump():
    device = _select_adb_device()
    result = subprocess.run(
        ["adb", "-s", device, "shell", "dumpsys", "notification", "--noredact"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=ADB_COMMAND_TIMEOUT_SECONDS,
        check=False,
    )
    if result.returncode:
        details = result.stderr.strip() or f"ADB exited with code {result.returncode}"
        raise RuntimeError(details)
    return result.stdout


def _read_notification_dump():
    return read_notification_dump()


def _display_alert(message):
    from engine.command import eel, ui

    eel.DisplayMessage(message)
    ui(eel.receiverText, message)


def _speak_with_windows(message):
    from engine.system_monitor import _speak_with_windows as windows_speak

    windows_speak(message)


def _speak(message):
    try:
        _display_alert(message)
    except Exception as error:
        print("WhatsApp alert display error:", error)

    try:
        _speak_with_windows(message)
    except Exception as error:
        print("WhatsApp Windows speech error:", error)
        from engine.command import speak

        speak(message)


class WhatsAppNotificationMonitor:
    def __init__(
        self,
        snapshot_provider=None,
        speaker=None,
        poll_interval=POLL_INTERVAL_SECONDS,
    ):
        self._snapshot_provider = snapshot_provider or read_notification_dump
        self._speaker = speaker or _speak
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
            name="whatsapp-notification-monitor",
            daemon=True,
        )
        self._worker.start()

    def stop(self):
        self._stop_event.set()
        if self._worker is not None:
            self._worker.join(timeout=ADB_COMMAND_TIMEOUT_SECONDS + 1)

    def check_once(self):
        notifications = parse_whatsapp_notifications(self._snapshot_provider())
        current_notifications = {
            item.key: item.fingerprint for item in notifications
        }

        if not self._initialized:
            self._active_notifications = current_notifications
            self._initialized = True
            return

        new_notifications = [
            item
            for item in notifications
            if self._active_notifications.get(item.key) != item.fingerprint
        ]
        self._active_notifications = current_notifications

        if _outgoing_action_is_active():
            return

        for item in new_notifications:
            if _outgoing_action_is_active():
                break
            try:
                self._speaker(item.announcement)
            except Exception as error:
                print("WhatsApp alert speech error:", error)

    def _run(self):
        last_error = None
        while not self._stop_event.is_set():
            try:
                self.check_once()
                if last_error is not None:
                    print("WhatsApp notification monitor reconnected to the phone.")
                    last_error = None
            except Exception as error:
                error_message = str(error)
                if error_message != last_error:
                    print("WhatsApp notification monitor error:", error)
                    last_error = error_message
            self._stop_event.wait(self._poll_interval)
