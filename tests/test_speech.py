import base64
import unittest
from unittest.mock import patch

from engine.speech import speak_with_windows


class WindowsSpeechTests(unittest.TestCase):
    @patch("engine.speech.subprocess.run")
    def test_speaks_text_with_windows_speech(self, run):
        speak_with_windows("What's next?")

        command = run.call_args.args[0]
        encoded_script = command[-1]
        script = base64.b64decode(encoded_script).decode("utf-16le")

        self.assertIn("$voice.Speak('What''s next?')", script)
        self.assertEqual(command[0], "powershell.exe")
        self.assertTrue(run.call_args.kwargs["check"])


if __name__ == "__main__":
    unittest.main()
