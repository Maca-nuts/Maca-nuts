import unittest
import xml.etree.ElementTree as ET
from unittest.mock import patch

from scripts.language_chart import chart_svg, collect_languages


class ChartTests(unittest.TestCase):
    @patch("scripts.language_chart.fetch_json")
    def test_collects_private_and_public_owned_repositories(self, fetch):
        fetch.side_effect = [
            {"login": "Owner"},
            [
                {"name": "public", "owner": {"login": "Owner"}, "fork": False, "archived": False, "private": False},
                {"name": "private", "owner": {"login": "Owner"}, "fork": False, "archived": False, "private": True},
                {"name": "fork", "owner": {"login": "Owner"}, "fork": True, "archived": False},
            ],
            {"Python": 3}, {"Python": 2, "C": 5},
        ]
        self.assertEqual(collect_languages("owner"), {"Python": 5, "C": 5})
        self.assertEqual(fetch.call_count, 4)

    @patch("scripts.language_chart.fetch_json")
    def test_rejects_another_accounts_token(self, fetch):
        fetch.return_value = {"login": "another"}
        with self.assertRaises(RuntimeError):
            collect_languages("owner")
        self.assertEqual(fetch.call_count, 1)

    def test_empty_and_theme(self):
        light = chart_svg({})
        dark = chart_svg({}, dark=True)
        ET.fromstring(light)
        ET.fromstring(dark)
        self.assertIn("No language data", light)
        self.assertNotEqual(light, dark)

    def test_percentages_and_escaping(self):
        svg = chart_svg({"C++": 3, "A&B": 1})
        ET.fromstring(svg)
        self.assertIn("75.0%", svg)
        self.assertIn("25.0%", svg)
        self.assertIn("A&amp;B", svg)

    def test_other_bucket(self):
        svg = chart_svg({f"Language {i}": 1 for i in range(8)})
        self.assertIn("Other", svg)
        self.assertIn("25.0%", svg)
        ET.fromstring(svg)


if __name__ == "__main__":
    unittest.main()
