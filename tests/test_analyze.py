import os
import tempfile
import unittest

from carcdecode.analyze import (
    DenialsError,
    build_report,
    decode_row,
    parse_amount,
    read_rows,
    split_codes,
)


def row(**overrides):
    base = {"claim_id": "C1", "payer": "Aetna", "carc": "CO-197", "amount": "100"}
    base.update(overrides)
    return base


class SplitTests(unittest.TestCase):
    def test_single_code(self):
        self.assertEqual(split_codes("CO-197"), ["CO-197"])

    def test_semicolon_and_comma(self):
        self.assertEqual(split_codes("CO-16;N265"), ["CO-16", "N265"])
        self.assertEqual(split_codes("CO-16, N265"), ["CO-16", "N265"])

    def test_slash_and_pipe(self):
        self.assertEqual(split_codes("CO-16/N265"), ["CO-16", "N265"])
        self.assertEqual(split_codes("CO-16|N265"), ["CO-16", "N265"])

    def test_blank_is_empty(self):
        self.assertEqual(split_codes(""), [])
        self.assertEqual(split_codes("   "), [])

    def test_amount_parsing(self):
        self.assertEqual(parse_amount("$1,234.50"), 1234.50)
        self.assertEqual(parse_amount("(75.00)"), -75.0)
        self.assertEqual(parse_amount(""), 0.0)

    def test_bad_amount_raises(self):
        with self.assertRaises(ValueError):
            parse_amount("twelve")


class DecodeRowTests(unittest.TestCase):
    def test_known_carc(self):
        item = decode_row(row(), 1)
        self.assertEqual(item.carc.label, "CO-197")
        self.assertEqual(item.category, "authorization")
        self.assertTrue(item.known)

    def test_rarc_column(self):
        item = decode_row(row(carc="CO-16", rarc="N575"), 1)
        self.assertEqual([remark.code for remark in item.rarcs], ["N575"])

    def test_remark_pasted_into_the_carc_column_still_decodes(self):
        item = decode_row(row(carc="CO-16;N265"), 1)
        self.assertEqual(item.carc.label, "CO-16")
        self.assertEqual([remark.code for remark in item.rarcs], ["N265"])
        self.assertEqual(item.unknown, [])

    def test_unknown_code_is_recorded(self):
        item = decode_row(row(carc="ZZ-9"), 1)
        self.assertIsNone(item.carc)
        self.assertEqual(item.unknown, ["ZZ-9"])
        self.assertFalse(item.known)
        self.assertIn("ZZ-9", item.headline)

    def test_unknown_remark_is_recorded(self):
        item = decode_row(row(rarc="N999"), 1)
        self.assertEqual(item.unknown, ["N999"])

    def test_category_falls_back_to_the_remark(self):
        item = decode_row(row(carc="", rarc="N575"), 1)
        self.assertEqual(item.category, "authorization")

    def test_blank_claim_id_gets_a_row_label(self):
        item = decode_row(row(claim_id=""), 7)
        self.assertEqual(item.claim_id, "row 7")

    def test_bad_amount_names_the_claim(self):
        with self.assertRaises(DenialsError) as caught:
            decode_row(row(amount="lots"), 1)
        self.assertIn("C1", str(caught.exception))

    def test_fix_text_comes_through(self):
        item = decode_row(row(), 1)
        self.assertIn("auth", item.fix.lower())


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.report = build_report([
            row(claim_id="A", carc="CO-197", amount="1000"),
            row(claim_id="B", carc="CO-197", amount="500"),
            row(claim_id="C", carc="CO-16", amount="250"),
            row(claim_id="D", carc="PR-1", amount="100"),
        ])

    def test_totals(self):
        self.assertEqual(len(self.report.denials), 4)
        self.assertEqual(self.report.total_amount(), 1850.0)

    def test_by_category_sorted_by_amount(self):
        top = self.report.by_category()[0]
        self.assertEqual(top[0], "authorization")
        self.assertEqual(top[1], 2)
        self.assertEqual(top[2], 1500.0)

    def test_by_code_counts(self):
        codes = dict((code, count) for code, count, _ in self.report.by_code())
        self.assertEqual(codes["CO-197"], 2)

    def test_by_payer(self):
        self.assertEqual(self.report.by_payer()[0][0], "Aetna")

    def test_decoded_share_is_one_when_all_known(self):
        self.assertEqual(self.report.decoded_share(), 1.0)

    def test_decoded_share_drops_with_unknown(self):
        report = build_report([row(carc="CO-197"), row(claim_id="Z", carc="ZZ-1")])
        self.assertAlmostEqual(report.decoded_share(), 0.5)

    def test_unknown_codes_counted(self):
        report = build_report([row(carc="ZZ-1"), row(claim_id="Y", carc="ZZ-1")])
        self.assertEqual(report.unknown_codes(), [("ZZ-1", 2)])

    def test_sorted_denials_by_amount(self):
        self.assertEqual([item.claim_id for item in self.report.sorted_denials()], ["A", "B", "C", "D"])

    def test_empty_report(self):
        report = build_report([])
        self.assertEqual(report.total_amount(), 0.0)
        self.assertEqual(report.by_category(), [])
        self.assertEqual(report.decoded_share(), 1.0)


class ReadRowsTests(unittest.TestCase):
    def _write(self, text):
        handle, path = tempfile.mkstemp(suffix=".csv")
        os.close(handle)
        with open(path, "w", encoding="utf-8") as stream:
            stream.write(text)
        self.addCleanup(os.unlink, path)
        return path

    def test_reads_and_normalises_headers(self):
        path = self._write("Claim_ID,Payer,CARC\nC1,Aetna,CO-197\n")
        rows = read_rows(path)
        self.assertEqual(rows[0]["carc"], "CO-197")

    def test_blank_rows_skipped(self):
        path = self._write("claim_id,carc\nC1,CO-197\n,\n")
        self.assertEqual(len(read_rows(path)), 1)

    def test_missing_carc_column(self):
        path = self._write("claim_id,payer\nC1,Aetna\n")
        with self.assertRaises(DenialsError) as caught:
            read_rows(path)
        self.assertIn("carc", str(caught.exception))

    def test_empty_file(self):
        path = self._write("")
        with self.assertRaises(DenialsError):
            read_rows(path)


if __name__ == "__main__":
    unittest.main()
