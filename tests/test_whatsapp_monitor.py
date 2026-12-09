import unittest
from unittest.mock import patch

from engine.whatsapp_monitor import (
    WhatsAppNotificationMonitor,
    _choose_adb_device,
    _read_notification_dump,
    parse_whatsapp_notifications,
    suppress_whatsapp_notifications_during_outgoing_action,
)


PRIVATE_NOTIFICATION = """NotificationRecord(0x1: pkg=com.whatsapp user=UserHandle{0} id=2 postTime=100)
  key=0|0|2|null|10000
  extras={
    android.title=Alex
    android.text=Are you free?
    android.isGroupConversation=false
  }
"""

GROUP_NOTIFICATION = """NotificationRecord(0x2: pkg=com.whatsapp user=UserHandle{0} id=3 postTime=200)
  key=0|0|3|null|10000
  extras={
    android.title=Taylor
    android.text=See you soon
    android.conversationTitle=Weekend plans
    android.isGroupConversation=true
  }
"""

UNKNOWN_NOTIFICATION = """NotificationRecord(0x3: pkg=com.whatsapp user=UserHandle{0} id=4 postTime=300)
  key=0|0|4|null|10000
  extras={
    android.title=+1 415 555 0134
    android.text=Hello
  }
"""


class WhatsAppNotificationParserTests(unittest.TestCase):
    def test_identifies_private_sender_without_speaking_message_body(self):
        notification = parse_whatsapp_notifications(PRIVATE_NOTIFICATION)[0]

        self.assertEqual(
            notification.announcement,
            "A WhatsApp message has arrived from Alex.",
        )
        self.assertNotIn("Are you free?", notification.announcement)

    def test_identifies_group_conversation(self):
        notification = parse_whatsapp_notifications(GROUP_NOTIFICATION)[0]

        self.assertEqual(
            notification.announcement,
            "A WhatsApp message has arrived in the Weekend plans group.",
        )

    def test_uses_phone_number_for_unknown_sender(self):
        notification = parse_whatsapp_notifications(UNKNOWN_NOTIFICATION)[0]

        self.assertEqual(
            notification.announcement,
            "A WhatsApp message has arrived from +1 415 555 0134.",
        )

    def test_removes_android_string_type_prefix_from_sender_name(self):
        dump = PRIVATE_NOTIFICATION.replace(
            "android.title=Alex",
            "android.title=string Arjun Sharma",
        )

        notification = parse_whatsapp_notifications(dump)[0]

        self.assertEqual(
            notification.announcement,
            "A WhatsApp message has arrived from Arjun Sharma.",
        )

    def test_ignores_notifications_from_other_apps(self):
        dump = PRIVATE_NOTIFICATION.replace("pkg=com.whatsapp", "pkg=com.example")

        self.assertEqual(parse_whatsapp_notifications(dump), [])

    def test_does_not_treat_a_generic_preview_as_the_sender(self):
        dump = """NotificationRecord(0x4: pkg=com.whatsapp user=UserHandle{0} id=5 postTime=400)
  key=0|0|5|null|10000
  extras={
    android.title=WhatsApp
    android.text=1 new message
  }
"""

        notification = parse_whatsapp_notifications(dump)[0]

        self.assertEqual(
            notification.announcement,
            "A WhatsApp message has arrived, but the sender is not shown in the notification.",
        )


class AdbDeviceSelectionTests(unittest.TestCase):
    def test_selects_the_only_wireless_device_when_usb_and_wifi_are_connected(self):
        selected = _choose_adb_device(
            ["3K367K001W700000", "192.0.2.147:5555"]
        )

        self.assertEqual(selected, "192.0.2.147:5555")

    def test_uses_an_explicit_device_override(self):
        selected = _choose_adb_device(
            ["usb-serial", "192.0.2.147:5555"],
            preferred_device="usb-serial",
        )

        self.assertEqual(selected, "usb-serial")

    def test_requires_an_override_when_multiple_wireless_devices_are_connected(self):
        with self.assertRaisesRegex(RuntimeError, "FRIDAY_ADB_DEVICE"):
            _choose_adb_device(["192.0.2.147:5555", "192.0.2.148:5555"])

    @patch("engine.whatsapp_monitor.subprocess.run")
    @patch("engine.whatsapp_monitor._select_adb_device", return_value="192.0.2.147:5555")
    def test_notification_dump_targets_the_selected_device(
        self, _select_device, run
    ):
        run.return_value.returncode = 0
        run.return_value.stdout = "notification dump"

        self.assertEqual(_read_notification_dump(), "notification dump")
        self.assertEqual(
            run.call_args.args[0],
            [
                "adb",
                "-s",
                "192.0.2.147:5555",
                "shell",
                "dumpsys",
                "notification",
                "--noredact",
            ],
        )


class WhatsAppNotificationMonitorTests(unittest.TestCase):
    def test_announces_only_new_or_updated_notifications(self):
        snapshots = iter(
            [
                PRIVATE_NOTIFICATION,
                PRIVATE_NOTIFICATION,
                PRIVATE_NOTIFICATION.replace(
                    "android.text=Are you free?",
                    "android.text=Call me later",
                ).replace("postTime=100", "postTime=400"),
            ]
        )
        announcements = []
        monitor = WhatsAppNotificationMonitor(
            snapshot_provider=lambda: next(snapshots),
            speaker=announcements.append,
        )

        monitor.check_once()
        monitor.check_once()
        monitor.check_once()

        self.assertEqual(
            announcements,
            [
                "A WhatsApp message has arrived from Alex.",
            ],
        )

    def test_suppresses_notifications_during_outgoing_actions_and_updates_baseline(self):
        outgoing_notification = PRIVATE_NOTIFICATION.replace(
            "android.text=Are you free?",
            "android.text=Good morning",
        ).replace("postTime=100", "postTime=400")
        snapshots = iter([PRIVATE_NOTIFICATION, outgoing_notification, outgoing_notification])
        announcements = []
        monitor = WhatsAppNotificationMonitor(
            snapshot_provider=lambda: next(snapshots),
            speaker=announcements.append,
        )

        monitor.check_once()
        with suppress_whatsapp_notifications_during_outgoing_action(grace_seconds=0):
            monitor.check_once()
        monitor.check_once()

        self.assertEqual(announcements, [])

    @patch("engine.whatsapp_monitor._display_alert")
    @patch("engine.whatsapp_monitor._speak_with_windows")
    def test_default_alert_speaker_uses_windows_speech(self, windows_speech, display):
        from engine.whatsapp_monitor import _speak

        message = "A WhatsApp message has arrived from Alex."
        _speak(message)

        display.assert_called_once_with(message)
        windows_speech.assert_called_once_with(message)


if __name__ == "__main__":
    unittest.main()
