import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from engine.browser_search import (
    build_search_url,
    identify_browser_open_request,
    open_browser,
)
from engine.features import openBrowserAndSearch


class BrowserSearchRequestTests(unittest.TestCase):
    def test_recognizes_supported_browser_commands(self):
        requests = {
            "open google": "google",
            "Friday, open Edge": "edge",
            "open microsoft edge browser": "edge",
            "open brave": "brave",
            "open brave browser": "brave",
        }

        for query, expected in requests.items():
            with self.subTest(query=query):
                self.assertEqual(
                    identify_browser_open_request(query, "Friday"),
                    expected,
                )

    def test_does_not_capture_other_open_requests(self):
        self.assertIsNone(
            identify_browser_open_request("open google maps", "Friday")
        )
        self.assertIsNone(
            identify_browser_open_request("what is microsoft edge", "Friday")
        )
        self.assertIsNone(
            identify_browser_open_request("open YouTube", "Friday")
        )

    def test_builds_encoded_search_urls_for_each_provider(self):
        query = "weather in New York & today"
        expected_endpoints = {
            "google": "https://www.google.com/search",
            "edge": "https://www.bing.com/search",
            "brave": "https://search.brave.com/search",
        }

        for provider, endpoint in expected_endpoints.items():
            with self.subTest(provider=provider):
                url = build_search_url(provider, query)
                parsed = urlparse(url)
                self.assertEqual(
                    f"{parsed.scheme}://{parsed.netloc}{parsed.path}",
                    endpoint,
                )
                self.assertEqual(parse_qs(parsed.query), {"q": [query]})

    @patch("engine.browser_search.os.startfile", create=True)
    def test_google_opens_the_search_url_in_the_default_browser(self, startfile):
        open_browser("google", "https://www.google.com/search?q=Friday")

        startfile.assert_called_once_with("https://www.google.com/search?q=Friday")

    @patch("engine.browser_search.subprocess.Popen")
    @patch(
        "engine.browser_search._find_browser_executable",
        return_value=Path("C:/Program Files/Microsoft Edge/msedge.exe"),
    )
    def test_edge_opens_the_search_url_in_edge(
        self, find_executable, popen
    ):
        open_browser("edge", "https://www.bing.com/search?q=Friday")

        popen.assert_called_once_with(
            [
                str(Path("C:/Program Files/Microsoft Edge/msedge.exe")),
                "https://www.bing.com/search?q=Friday",
            ]
        )


class BrowserSearchFlowTests(unittest.TestCase):
    @patch("engine.actions.applications.open_browser")
    @patch(
        "engine.actions.applications.takecommand",
        return_value="examples of living things",
    )
    @patch("engine.actions.applications.speak")
    def test_prompts_once_and_opens_search_without_speaking_results(
        self, speak, takecommand, open_browser
    ):
        openBrowserAndSearch("edge")

        self.assertEqual(open_browser.call_count, 2)
        takecommand.assert_called_once_with()
        speak.assert_called_once_with("What would you like to search for?")
        self.assertEqual(
            open_browser.call_args.args,
            ("edge", "https://www.bing.com/search?q=examples+of+living+things"),
        )


if __name__ == "__main__":
    unittest.main()
