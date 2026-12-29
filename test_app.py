
import unittest
from unittest.mock import patch

import app as app_module


class FlaskAppTests(unittest.TestCase):

    def setUp(self):
        app_module.app.config["TESTING"] = True
        self.client = app_module.app.test_client()

    def test_home_page(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)

    def test_empty_csv(self):
        response = self.client.post(
            "/api/process",
            data="",
            content_type="text/csv"
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("Error", response.get_json())

    def test_whitespace_csv(self):
        response = self.client.post(
            "/api/process",
            data="   ",
            content_type="text/csv"
        )

        self.assertEqual(response.status_code, 400)

    def test_valid_csv(self):
        expected_result = {"status": "success"}

        def fake_parser(temp_path):
            self.assertTrue(temp_path.exists())
            return expected_result

        with patch.object(
            app_module,
            "parse_ioc_csv",
            side_effect=fake_parser
        ):
            response = self.client.post(
                "/api/process",
                data="indicator,type\nexample.com,domain",
                content_type="text/csv"
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), expected_result)

    def test_file_too_large(self):
        large_data = b"x" * (2 * 1024 * 1024 + 1)

        response = self.client.post(
            "/api/process",
            data=large_data,
            content_type="text/csv"
        )

        self.assertEqual(response.status_code, 413)


if __name__ == "__main__":
    unittest.main()

