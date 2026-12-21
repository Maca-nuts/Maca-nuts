import unittest
import xml.etree.ElementTree as ET

from scripts.language_chart import chart_svg


class ChartTests(unittest.TestCase):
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
