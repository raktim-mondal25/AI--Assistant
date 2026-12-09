import unittest

from engine.email_monitor import (
    EMAIL_ARRIVAL_ANNOUNCEMENT,
    GmailNotificationMonitor,
    parse_gmail_notifications,
)


GMAIL_NOTIFICATION = """NotificationRecord(0x1: pkg=com.google.android.gm user=UserHandle{0} id=42 postTime=100)
  key=0|com.google.android.gm|message-key|42|10000
  extras={
    android.title=Sender Name <sender@example.com>
    android.text=Private email subject and message preview
  }
"""

OTHER_APP_NOTIFICATION = GMAIL_NOTIFICATION.replace(
    "pkg=com.google.android.gm",
    "pkg=com.example",
)


class GmailNotificationParserTests(unittest.TestCase):
    def test_only_extracts_gmail_notification_metadata(self):
        notifications = parse_gmail_notifications(GMAIL_NOTIFICATION)

        self.assertEqual(len(notifications), 1)
        self.assertEqual(
            notifications[0].key,
            "0|com.google.android.gm|message-key|42|10000",
        )
        self.assertEqual(notifications[0].fingerprint, ("100",))
        self.assertFalse(hasattr(notifications[0], "announcement"))
        self.assertNotIn("sender@example.com", repr(notifications[0]))
        self.assertNotIn("Private email", repr(notifications[0]))

    def test_ignores_notifications_from_other_apps(self):
        self.assertEqual(parse_gmail_notifications(OTHER_APP_NOTIFICATION), [])


class GmailNotificationMonitorTests(unittest.TestCase):
    def test_announces_new_email_once_without_disclosing_notification_content(self):
        updated_notification = GMAIL_NOTIFICATION.replace(
            "postTime=100",
            "postTime=200",
        )
        snapshots = iter(
            [
                GMAIL_NOTIFICATION,
                GMAIL_NOTIFICATION,
                updated_notification,
                updated_notification,
            ]
        )
        announcements = []
        monitor = GmailNotificationMonitor(
            snapshot_provider=lambda: next(snapshots),
            speaker=announcements.append,
        )

        monitor.check_once()
        monitor.check_once()
        monitor.check_once()
        monitor.check_once()

        self.assertEqual(announcements, [EMAIL_ARRIVAL_ANNOUNCEMENT])
        self.assertNotIn("sender@example.com", announcements[0])
        self.assertNotIn("Private email", announcements[0])

    def test_announces_new_emails_even_when_notification_updates_share_a_poll(self):
        second_notification = GMAIL_NOTIFICATION.replace(
            "message-key|42",
            "another-key|43",
        ).replace("id=42", "id=43").replace("postTime=100", "postTime=200")
        snapshots = iter(
            [
                "",
                GMAIL_NOTIFICATION + second_notification,
            ]
        )
        announcements = []
        monitor = GmailNotificationMonitor(
            snapshot_provider=lambda: next(snapshots),
            speaker=announcements.append,
        )

        monitor.check_once()
        monitor.check_once()

        self.assertEqual(announcements, [EMAIL_ARRIVAL_ANNOUNCEMENT])


if __name__ == "__main__":
    unittest.main()
