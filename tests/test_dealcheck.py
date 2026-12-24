import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dealcheck import analyze, check_link, extract_claims, parse_x_status_id, render_markdown


class TestParse(unittest.TestCase):
    def test_status_id(self):
        self.assertEqual(
            parse_x_status_id("https://x.com/choopyplug1/status/2135763941234258252"),
            "2135763941234258252",
        )
        self.assertIsNone(parse_x_status_id("https://example.com/about"))


class TestClaims(unittest.TestCase):
    def test_money_duration_free(self):
        claims = extract_claims("Grok Ultra free for 6 months, worth $200/mo!")
        kinds = {c.kind for c in claims}
        self.assertEqual(kinds, {"money", "duration", "free"})


class TestLinks(unittest.TestCase):
    def test_official(self):
        self.assertTrue(check_link("https://grok.com/builders").official)
        self.assertTrue(check_link("https://docs.grok.com/pricing").official)

    def test_unofficial_hosting(self):
        link = check_link("https://nopayai.web.app/grokbot")
        self.assertFalse(link.official)
        self.assertIn("个人站", link.note)


class TestAnalyze(unittest.TestCase):
    def test_grok_case_flags(self):
        # 真实案例：2026-12-23 的 Grok Ultra 帖子，标题拼凑了初创额度的 6 个月
        report = analyze(
            "https://x.com/choopyplug1/status/2135763941234258252",
            "Grok Ultra + GrokBot free for 6 months\n\nnopayai.web.app/grokbot\n\n"
            "Save for later + Grok Build for $0!",
        )
        self.assertLess(report.score, 60)
        self.assertTrue(any("非官方" in f for f in report.red_flags))

    def test_clean_official_post(self):
        report = analyze("x", "Grok for Builders is open. Apply at https://grok.com/builders")
        self.assertEqual(report.score, 100)
        self.assertEqual(report.red_flags, [])

    def test_render_has_sections(self):
        md = render_markdown(analyze("x", "free $100 for 3 months https://example.web.app"))
        for section in ("真假", "真实成本", "到期日", "坑"):
            self.assertIn(section, md)


if __name__ == "__main__":
    unittest.main()
