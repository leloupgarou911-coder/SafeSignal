import unittest

from core.language import detect_language


class LanguageTests(unittest.TestCase):
    def test_arabic_script(self):
        self.assertEqual(detect_language("تم إيقاف حسابك، تحقق الآن"), "ar")

    def test_english_vocabulary(self):
        self.assertEqual(detect_language("Your account is suspended, verify your password"), "en")

    def test_french_vocabulary(self):
        self.assertEqual(detect_language("Votre compte est urgent, cliquez pour vérifier"), "fr")

    def test_algerian_service_names_in_french_message(self):
        self.assertEqual(detect_language("Votre compte BaridiMob est bloqué, vérifiez"), "fr")

    def test_algerian_darija_arabizi(self):
        self.assertEqual(detect_language("Salam, rani n7aws 3la compte ta3i, wach rak?"), "ar")

    def test_single_shared_word_does_not_trigger_arabizi(self):
        self.assertEqual(detect_language("Bonjour, saha et merci pour votre aide"), "fr")

    def test_mixed_arabic_and_latin_script(self):
        self.assertEqual(detect_language("Hello, حسابك موقوف"), "ar")

    def test_empty_and_unknown_text_fallback(self):
        self.assertEqual(detect_language(""), "fr")
        self.assertEqual(detect_language("xyz qwerty"), "fr")


if __name__ == "__main__":
    unittest.main()
