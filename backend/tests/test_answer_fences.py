import unittest
from app.chatbot.answer_sanitizer import AnswerSanitizer


class AnswerFenceTests(unittest.TestCase):
    def test_fenced_body_is_removed_and_prose_retained(self):
        raw = "Summary\n```python\npassword = get_value()\nprint(password)\n```\nEnd"
        self.assertEqual(AnswerSanitizer.sanitize(raw), "Summary\nEnd")
        self.assertEqual(AnswerSanitizer.sanitize(raw, code_allowed=True), raw)

    def test_unterminated_fence_is_removed(self):
        self.assertEqual(AnswerSanitizer.sanitize("Summary\n```\nprint(value)"), "Summary")
