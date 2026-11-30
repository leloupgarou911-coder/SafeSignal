import unittest
from unittest.mock import patch

from services.analysis_service import analyze_for_interface


class AnalysisServiceTests(unittest.TestCase):
    @patch("services.analysis_service.detect_language", return_value="en")
    @patch("services.analysis_service.analyze_message")
    @patch("services.analysis_service.get_custom_rules", return_value=[(1, "verify", "Verification", "Check independently")])
    def test_analysis_combines_detector_report_and_detected_language(
        self, get_rules, analyze_message, detect_language
    ):
        analyze_message.return_value = {
            "language": "fr",
            "findings": [],
            "general_advice": [],
            "rule_count": 0,
        }

        report = analyze_for_interface("Please verify your account", "fr")

        get_rules.assert_called_once_with()
        analyze_message.assert_called_once_with(
            "Please verify your account",
            "fr",
            custom_rules=[(1, "verify", "Verification", "Check independently")],
        )
        detect_language.assert_called_once_with("Please verify your account")
        self.assertEqual(report["detected_language"], "en")
        self.assertEqual(report["language"], "fr")

    @patch("services.analysis_service.get_custom_rules", return_value=[])
    @patch("services.analysis_service.analyze_message")
    @patch("services.analysis_service.detect_language", return_value="fr")
    def test_custom_rules_can_be_disabled(
        self, detect_language, analyze_message, get_rules
    ):
        analyze_message.return_value = {"language": "fr", "findings": [], "general_advice": [], "rule_count": 0}

        analyze_for_interface("Bonjour", "fr", use_custom_rules=False)

        get_rules.assert_not_called()
        analyze_message.assert_called_once_with("Bonjour", "fr", custom_rules=[])

    def test_rejects_non_string_message(self):
        with self.assertRaises(TypeError):
            analyze_for_interface(None)

    def test_rejects_empty_message(self):
        with self.assertRaises(ValueError):
            analyze_for_interface("  ")

    def test_rejects_oversized_message(self):
        with self.assertRaises(ValueError):
            analyze_for_interface("x" * 20_001)


if __name__ == "__main__":
    unittest.main()
