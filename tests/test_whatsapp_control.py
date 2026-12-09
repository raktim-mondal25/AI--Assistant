import base64
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from engine.whatsapp_control import (
    _build_accessibility_script,
    build_whatsapp_url,
    invoke_whatsapp_action,
    open_whatsapp_action,
)


class WhatsAppUrlTests(unittest.TestCase):
    def test_encodes_message_as_url_data_without_shell_quotes(self):
        message = "good morning & see you"
        url = build_whatsapp_url("+91 98765 43210", message, include_message=True)
        parsed = urlparse(url)

        self.assertEqual(parsed.scheme, "whatsapp")
        self.assertEqual(parsed.netloc, "send")
        self.assertEqual(
            parse_qs(parsed.query),
            {"phone": ["919876543210"], "text": [message]},
        )
        self.assertNotIn("'good morning'", url)

    def test_does_not_add_message_text_for_calls(self):
        url = build_whatsapp_url("+91 98765 43210", "ignored", include_message=False)

        self.assertEqual(
            parse_qs(urlparse(url).query),
            {"phone": ["919876543210"]},
        )

    def test_rejects_empty_or_non_numeric_phone_numbers(self):
        with self.assertRaises(ValueError):
            build_whatsapp_url("not a phone number")


class WhatsAppActionTests(unittest.TestCase):
    @patch("engine.whatsapp_control.invoke_whatsapp_action")
    @patch("engine.whatsapp_control.os.startfile", create=True)
    def test_launches_once_and_invokes_one_send_action(
        self, startfile, invoke_action
    ):
        open_whatsapp_action("+91 98765 43210", "message", "good morning")

        startfile.assert_called_once()
        self.assertEqual(
            parse_qs(urlparse(startfile.call_args.args[0]).query),
            {"phone": ["919876543210"], "text": ["good morning"]},
        )
        invoke_action.assert_called_once_with("message")

    @patch(
        "engine.whatsapp_control.invoke_whatsapp_action",
        side_effect=RuntimeError("Could not find the WhatsApp send button."),
    )
    @patch("engine.whatsapp_control.os.startfile", create=True)
    def test_does_not_retry_a_send_when_accessibility_confirmation_fails(
        self, startfile, invoke_action
    ):
        with self.assertRaisesRegex(RuntimeError, "send button"):
            open_whatsapp_action("+91 98765 43210", "message", "good morning")

        startfile.assert_called_once()
        invoke_action.assert_called_once_with("message")

    def test_accessibility_scripts_use_semantic_buttons_not_tab_navigation(self):
        expected_patterns = {
            "message": "send",
            "call": "voice",
            "video call": "video",
        }

        for action, expected in expected_patterns.items():
            with self.subTest(action=action):
                script = _build_accessibility_script(action)

                self.assertIn(expected, script)
                self.assertIn("ControlType]::Button", script)
                self.assertIn("InvokePattern", script)
                self.assertNotIn("SendKeys", script)
                self.assertNotIn("Tab", script)

    @patch("engine.whatsapp_control.subprocess.run")
    def test_encodes_powershell_accessibility_script(self, run):
        run.return_value.returncode = 0

        invoke_whatsapp_action("call")

        encoded_script = run.call_args.args[0][-1]
        script = base64.b64decode(encoded_script).decode("utf-16le")
        self.assertIn("voice", script)
        self.assertIn("InvokePattern", script)
        self.assertFalse(run.call_args.kwargs["check"])


if __name__ == "__main__":
    unittest.main()
