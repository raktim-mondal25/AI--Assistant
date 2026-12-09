import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from engine.command import _allCommandsWorker
from engine.features import openYoutubeAndSearch
from engine.youtube_search import (
    build_youtube_search_url,
    is_open_youtube_request,
    parse_youtube_follow_up,
)


class YouTubeIntentTests(unittest.TestCase):
    def test_recognizes_open_youtube_request(self):
        self.assertTrue(is_open_youtube_request("open youtube"))
        self.assertTrue(is_open_youtube_request("Friday, open YouTube!?", "Friday"))
        self.assertFalse(is_open_youtube_request("open youtube music"))
        self.assertFalse(is_open_youtube_request("play this on youtube"))

    def test_parses_play_and_search_follow_ups(self):
        self.assertEqual(
            parse_youtube_follow_up("play Steal My Girl"),
            ("play", "Steal My Girl"),
        )
        self.assertEqual(
            parse_youtube_follow_up("search for living things"),
            ("search", "living things"),
        )
        self.assertEqual(
            parse_youtube_follow_up("find funny cat videos on YouTube"),
            ("search", "funny cat videos"),
        )
        self.assertIsNone(parse_youtube_follow_up("show me something"))

    def test_builds_encoded_youtube_search_url(self):
        url = build_youtube_search_url("cats & dogs")

        self.assertEqual(
            parse_qs(urlparse(url).query),
            {"search_query": ["cats & dogs"]},
        )


class OpenYouTubeFlowTests(unittest.TestCase):
    @patch("engine.actions.youtube.open_youtube_and_search")
    @patch("engine.command.ui")
    def test_open_youtube_command_uses_the_youtube_follow_up_flow(
        self, _ui, open_youtube
    ):
        with patch("engine.command.eel.senderText", create=True):
            _allCommandsWorker("open youtube")

        open_youtube.assert_called_once_with("open youtube")

    @patch("engine.actions.youtube.play_youtube")
    @patch("engine.command.ui")
    def test_direct_youtube_play_command_still_plays_immediately(
        self, _ui, play_youtube
    ):
        with patch("engine.command.eel.senderText", create=True):
            _allCommandsWorker("play Steal My Girl on youtube")

        play_youtube.assert_called_once_with("play Steal My Girl on youtube")

    @patch("engine.actions.youtube.open_command")
    @patch("engine.actions.youtube.takecommand", return_value="play Steal My Girl")
    @patch("engine.actions.youtube.speak")
    @patch("engine.actions.youtube.kit.playonyt")
    def test_open_youtube_then_play_item(
        self, play_youtube, speak, takecommand, open_command
    ):
        openYoutubeAndSearch("open youtube")

        open_command.assert_called_once_with("open youtube")
        takecommand.assert_called_once_with()
        play_youtube.assert_called_once_with("Steal My Girl")
        speak.assert_any_call(
            "What would you like to see? Say play followed by a title, "
            "or search for something. Say cancel to stop."
        )

    @patch("engine.actions.youtube.open_command")
    @patch(
        "engine.actions.youtube.takecommand",
        side_effect=["", "I want to watch something", "play Steal My Girl"],
    )
    @patch("engine.actions.youtube.speak")
    @patch("engine.actions.youtube.kit.playonyt")
    def test_retries_after_timeout_and_unrecognized_follow_up(
        self, play_youtube, speak, takecommand, open_command
    ):
        openYoutubeAndSearch("open youtube")

        self.assertEqual(takecommand.call_count, 3)
        open_command.assert_called_once_with("open youtube")
        play_youtube.assert_called_once_with("Steal My Girl")
        self.assertEqual(speak.call_count, 4)

    @patch("engine.actions.youtube.open_command")
    @patch("engine.actions.youtube.takecommand", return_value="cancel")
    @patch("engine.actions.youtube.speak")
    @patch("engine.actions.youtube.kit.playonyt")
    def test_cancel_exits_the_retry_loop(
        self, play_youtube, speak, takecommand, open_command
    ):
        openYoutubeAndSearch("open youtube")

        takecommand.assert_called_once_with()
        open_command.assert_called_once_with("open youtube")
        play_youtube.assert_not_called()
        speak.assert_called_with("Okay, cancelled.")

    @patch("engine.actions.youtube.open_command")
    @patch(
        "engine.actions.youtube.takecommand",
        return_value="search for living things",
    )
    @patch("engine.actions.youtube.speak")
    @patch("engine.actions.youtube.webbrowser.open")
    def test_open_youtube_then_search_item(
        self, open_url, speak, _takecommand, open_command
    ):
        openYoutubeAndSearch("open youtube")

        open_command.assert_called_once_with("open youtube")
        open_url.assert_called_once_with(
            "https://www.youtube.com/results?search_query=living+things"
        )
        speak.assert_called_once()


if __name__ == "__main__":
    unittest.main()
