import unittest
from unittest.mock import patch

from services import history_service, ocr_service, custom_rules_service


class ApplicationServiceBoundaryTests(unittest.TestCase):
    @patch("services.ocr_service._extract_text", return_value="extracted")
    def test_ocr_service_delegates_without_changing_payload(self, extract):
        result = ocr_service.extract_uploaded_text(b"image-bytes", "eng")
        self.assertEqual(result, "extracted")
        extract.assert_called_once_with(b"image-bytes", "eng")

    @patch("services.history_service._save_analysis", return_value=True)
    def test_history_service_preserves_explicit_consent(self, save):
        report = {"findings": []}
        self.assertTrue(history_service.save_consented_analysis(report, "message", consent=True))
        save.assert_called_once_with(report, "message", consent=True)

    @patch("services.history_service._save_analysis", return_value=False)
    def test_history_service_can_decline_persistence(self, save):
        self.assertFalse(history_service.save_consented_analysis({"findings": []}, "message"))
        save.assert_called_once_with({"findings": []}, "message", consent=False)

    @patch("services.history_service._list_history", return_value=[{"id": 1}])
    def test_history_service_returns_recent_rows(self, list_rows):
        self.assertEqual(history_service.get_recent_history(), [{"id": 1}])
        list_rows.assert_called_once_with()

    @patch("services.history_service._clear_history")
    def test_history_service_deletes_history(self, clear):
        history_service.erase_history()
        clear.assert_called_once_with()

    @patch("services.custom_rules_service._add_custom_rule", return_value=True)
    def test_custom_rule_creation_delegates(self, add):
        self.assertTrue(custom_rules_service.create_custom_rule("word", "label", "why"))
        add.assert_called_once_with("word", "label", "why")

    @patch("services.custom_rules_service._get_custom_rules", return_value=[])
    def test_custom_rule_listing_delegates(self, get):
        self.assertEqual(custom_rules_service.get_saved_custom_rules(), [])
        get.assert_called_once_with()

    @patch("services.custom_rules_service._delete_custom_rule")
    def test_custom_rule_removal_delegates(self, delete):
        custom_rules_service.remove_custom_rule(7)
        delete.assert_called_once_with(7)


if __name__ == "__main__":
    unittest.main()
