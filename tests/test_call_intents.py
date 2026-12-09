import unittest

from engine.command_intents import (
    clean_contact_query,
    is_call_request,
    is_video_call_request,
    is_voice_call_request,
)


class CallIntentTests(unittest.TestCase):
    def test_voice_call_phrases_are_routed_as_calls(self):
        for query in (
            "make a voice call to abc",
            "phone call to abc",
            "make an audio call to abc",
            "make a call to abc",
        ):
            with self.subTest(query=query):
                self.assertTrue(is_call_request(query))
                self.assertTrue(is_voice_call_request(query))
                self.assertFalse(is_video_call_request(query))

    def test_video_call_remains_a_distinct_call_action(self):
        query = "make a video call to abc"

        self.assertTrue(is_call_request(query))
        self.assertTrue(is_video_call_request(query))
        self.assertFalse(is_voice_call_request(query))

    def test_voice_call_words_are_removed_before_contact_search(self):
        contact_name = clean_contact_query(
            "make a voice call to abc on WhatsApp",
            assistant_name="Friday",
        )

        self.assertEqual(contact_name, "abc")

    def test_unrelated_questions_are_not_routed_to_call_handler(self):
        self.assertFalse(is_call_request("what is a voice call"))


if __name__ == "__main__":
    unittest.main()
