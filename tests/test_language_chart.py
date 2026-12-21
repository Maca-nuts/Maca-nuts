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
                {"name": "archived", "owner": {"login": "Owner"}, "fork": False, "archived": True},
                {"name": "other", "owner": {"login": "Other"}, "fork": False, "archived": False},
                {"name": "empty", "owner": {"login": "Owner"}, "fork": False, "archived": False},
            ],
            {"Python": 3}, {"Python": 200, "C": 500}, {},
        ]
        shares = collect_languages("owner")
        self.assertAlmostEqual(shares["Python"], (1 + 2 / 7) / 2)
        self.assertAlmostEqual(shares["C"], (5 / 7) / 2)
        self.assertEqual(fetch.call_count, 5)

    @patch("scripts.language_chart.fetch_json")
    def test_large_repository_has_equal_weight(self, fetch):
        repos = [{"name": name, "owner": {"login": "Owner"}, "fork": False, "archived": False}
                 for name in ("large", "small")]
        fetch.side_effect = [{"login": "Owner"}, repos, {"C": 1000000}, {"Python": 1}]
        self.assertEqual(collect_languages("Owner"), {"C": 0.5, "Python": 0.5})

    @patch("scripts.language_chart.fetch_json")
    def test_all_repositories_empty(self, fetch):
        fetch.side_effect = [{"login": "Owner"}, [
            {"name": "empty", "owner": {"login": "Owner"}, "fork": False, "archived": False}
        ], {}]
        self.assertEqual(collect_languages("Owner"), {})

    @patch("scripts.language_chart.fetch_json")
    def test_collects_all_pages(self, fetch):
        skipped = [{"name": str(i), "owner": {"login": "Owner"}, "fork": True, "archived": False}
                   for i in range(100)]
        fetch.side_effect = [{"login": "Owner"}, skipped, [
            {"name": "last", "owner": {"login": "Owner"}, "fork": False, "archived": False}
        ], {"C": 10}]
        self.assertEqual(collect_languages("Owner"), {"C": 1.0})
        self.assertIn("page=2", fetch.call_args_list[2].args[0])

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

    def test_github_language_colors_are_independent_of_rank(self):
        for totals in ({"C": 3, "Python": 1}, {"Python": 3, "C": 1}):
            svg = chart_svg(totals)
            self.assertIn('stroke="#555555"', svg)
            self.assertIn('stroke="#3572A5"', svg)
        self.assertIn('stroke="#8b949e"', chart_svg({"Unknown language": 1}))


if __name__ == "__main__":
    unittest.main()
