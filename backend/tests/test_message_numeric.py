import unittest
from app.chatbot.message_normalizer import MessageNormalizer


class MessageNumericTests(unittest.TestCase):
    def test_decimal_values_stay_intact(self):
        self.assertEqual(MessageNormalizer.normalize_text("Montant 12.50 ou 1,25"), "montant 12.50 ou 1,25")

    def test_phrase_replacement_does_not_change_identifiers(self):
        self.assertEqual(MessageNormalizer.normalize_text("event bus event busbar"), "eventbus event busbar")
        self.assertEqual(MessageNormalizer.normalize_text("Fast-forward"), "fast forward")
