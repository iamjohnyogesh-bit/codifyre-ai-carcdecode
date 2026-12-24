import datetime as dt
import json
import unittest

from carcdecode.analyze import build_report
from carcdecode.render import build_html, label, money, render_csv, render_json, render_text


def report(extra=None):
    rows = [
        {"claim_id": "CLM-1", "payer": "Aetna", "carc": "CO-197", "rarc": "N575", "amount": "1000",
         "owner": "Priya"},
        {"claim_id": "CLM-2", "payer": "Cigna", "carc": "CO-16", "amount": "250.50", "owner": "Arun"},
    ]
    if extra:
        rows.append(extra)
    return build_report(rows)


class TextTests(unittest.TestCase):
    def test_header_and_totals(self):
        text = render_text(report())
        self.assertIn("carcdecode 1.0.0", text)
        self.assertIn("2 denials, $1,250.50 at stake, 100% decoded", text)

    def test_category_labels_are_readable(self):
        text = render_text(report())
        self.assertIn("Authorization", text)
        self.assertIn("Coding and data", text)

    def test_top_codes_show_meaning(self):
        text = render_text(report())
        self.assertIn("CO-197", text)
        self.assertIn("Prior authorization", text)

    def test_top_limit_is_respected(self):
        text = render_text(report(), top=1)
        self.assertIn("top codes (1 of 2)", text)

    def test_unknown_codes_section(self):
        text = render_text(report({"claim_id": "X", "carc": "ZZ-9", "amount": "5"}))
        self.assertIn("codes not in the table (1)", text)
        self.assertIn("ZZ-9", text)

    def test_problems_section(self):
        text = render_text(build_report([{"claim_id": "B", "carc": "CO-1", "amount": "x"}]))
        self.assertIn("problems (1)", text)

    def test_label_helper(self):
        self.assertEqual(label("patient_responsibility"), "Patient responsibility")
        self.assertEqual(label("weird_bucket"), "Weird Bucket")

    def test_money(self):
        self.assertEqual(money(1234.5), "$1,234.50")


class JsonTests(unittest.TestCase):
    def setUp(self):
        self.payload = json.loads(render_json(report()))

    def test_totals(self):
        self.assertEqual(self.payload["tool"], "carcdecode")
        self.assertEqual(self.payload["totals"]["denials"], 2)
        self.assertEqual(self.payload["totals"]["amount"], 1250.5)

    def test_by_category_has_labels(self):
        first = self.payload["by_category"][0]
        self.assertIn("label", first)
        self.assertEqual(first["label"], "Authorization")

    def test_denial_carries_meaning_and_fix(self):
        item = self.payload["denials"][0]
        self.assertEqual(item["carc"], "CO-197")
        self.assertTrue(item["meaning"])
        self.assertTrue(item["fix"])
        self.assertEqual(item["rarc"], ["N575"])

    def test_unknown_codes_listed(self):
        payload = json.loads(render_json(report({"claim_id": "X", "carc": "ZZ-9"})))
        self.assertEqual(payload["unknown_codes"][0]["code"], "ZZ-9")


class CsvTests(unittest.TestCase):
    def test_header_and_rows(self):
        lines = render_csv(report()).strip().splitlines()
        self.assertTrue(lines[0].startswith("claim_id,payer,amount"))
        self.assertEqual(len(lines), 3)
        self.assertIn("CO-197", lines[1])

    def test_quotes_are_escaped(self):
        rows = [{"claim_id": "C,1", "carc": "CO-197", "amount": "10"}]
        text = render_csv(build_report(rows))
        self.assertIn('"C,1"', text)


class HtmlTests(unittest.TestCase):
    def test_self_contained_and_light_first(self):
        page = build_html(report(), source="denials.csv",
                          generated_at=dt.datetime(2026, 12, 24, 21, 0))
        self.assertTrue(page.startswith("<!DOCTYPE html>"))
        self.assertIn("Codifyre AI", page)
        self.assertIn("theme-toggle", page)
        self.assertIn("codifyre-carcdecode-theme", page)
        self.assertNotIn('<body class="dark"', page)

    def test_cards_and_panels(self):
        page = build_html(report())
        self.assertIn("Biggest bucket", page)
        self.assertIn("Work by category", page)
        self.assertIn("Codes by volume", page)
        self.assertIn("Denial by denial", page)

    def test_bar_widths_are_percentages(self):
        page = build_html(report())
        self.assertIn('<div class="track"><i style="width:100.0%"></i></div>', page)

    def test_escapes_data(self):
        rows = [{"claim_id": "<script>x</script>", "payer": "A & B", "carc": "CO-197", "amount": "10"}]
        page = build_html(build_report(rows))
        self.assertNotIn("<script>x</script>", page)
        self.assertIn("&lt;script&gt;x&lt;/script&gt;", page)
        self.assertIn("A &amp; B", page)

    def test_unknown_panel(self):
        page = build_html(report({"claim_id": "X", "carc": "ZZ-9"}))
        self.assertIn("Codes not in the table", page)

    def test_only_external_assets_are_fonts(self):
        page = build_html(report())
        self.assertNotIn("<img", page)
        self.assertEqual(page.count("https://"), 3)


if __name__ == "__main__":
    unittest.main()
