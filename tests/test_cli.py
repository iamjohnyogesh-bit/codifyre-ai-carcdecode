import contextlib
import io
import json
import os
import tempfile
import unittest

from carcdecode.cli import main

DENIALS = """claim_id,payer,carc,rarc,amount,owner
CLM-1,Aetna,CO-197,N575,1000.00,Priya
CLM-2,Cigna,CO-16,,250.50,Arun
"""


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.path = os.path.join(self.tmp, "denials.csv")
        with open(self.path, "w", encoding="utf-8") as handle:
            handle.write(DENIALS)

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_text_output(self):
        code, out, _ = self.run_cli(self.path)
        self.assertEqual(code, 0)
        self.assertIn("CLM-1" if "CLM-1" in out else "Authorization", out)
        self.assertIn("2 denials", out)

    def test_json_output(self):
        code, out, _ = self.run_cli(self.path, "--format", "json")
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(payload["totals"]["denials"], 2)

    def test_csv_output(self):
        code, out, _ = self.run_cli(self.path, "--format", "csv")
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("claim_id,payer,amount"))

    def test_html_written(self):
        target = os.path.join(self.tmp, "report.html")
        code, _, err = self.run_cli(self.path, "--html", target)
        self.assertEqual(code, 0)
        self.assertTrue(os.path.exists(target))
        self.assertIn("Codifyre AI", open(target, encoding="utf-8").read())
        self.assertIn("wrote", err)

    def test_quiet_writes_html_only(self):
        target = os.path.join(self.tmp, "quiet.html")
        code, out, _ = self.run_cli(self.path, "--html", target, "--quiet")
        self.assertEqual(code, 0)
        self.assertEqual(out, "")
        self.assertTrue(os.path.exists(target))

    def test_explain_one_code(self):
        code, out, _ = self.run_cli("--code", "CO-197")
        self.assertEqual(code, 0)
        self.assertIn("CO-197", out)
        self.assertIn("usual first move", out)

    def test_explain_remark_code(self):
        code, out, _ = self.run_cli("--code", "N575")
        self.assertEqual(code, 0)
        self.assertIn("authorization number was not found", out)

    def test_explain_unknown_code_exits_one(self):
        code, _, err = self.run_cli("--code", "ZZ-99")
        self.assertEqual(code, 1)
        self.assertIn("not in the table", err)

    def test_list_codes(self):
        code, out, _ = self.run_cli("--list-codes")
        self.assertEqual(code, 0)
        self.assertIn("CO-197", out)
        self.assertIn("N575", out)
        self.assertGreater(len(out.splitlines()), 80)

    def test_strict_exits_one_on_unknown(self):
        path = os.path.join(self.tmp, "odd.csv")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("claim_id,carc\nC1,ZZ-9\n")
        code, _, err = self.run_cli(path, "--strict")
        self.assertEqual(code, 1)
        self.assertIn("ZZ-9", err)

    def test_strict_passes_when_all_known(self):
        code, _, _ = self.run_cli(self.path, "--strict")
        self.assertEqual(code, 0)

    def test_missing_file_exits_two(self):
        code, _, err = self.run_cli(os.path.join(self.tmp, "nope.csv"))
        self.assertEqual(code, 2)
        self.assertIn("carcdecode:", err)

    def test_missing_column_exits_two(self):
        path = os.path.join(self.tmp, "thin.csv")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("claim_id,payer\nC1,Aetna\n")
        code, _, err = self.run_cli(path)
        self.assertEqual(code, 2)
        self.assertIn("carc", err)

    def test_bad_amount_row_is_reported_but_exit_zero(self):
        path = os.path.join(self.tmp, "bad.csv")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(DENIALS + "CLM-3,Aetna,CO-16,,lots,Arun\n")
        code, out, err = self.run_cli(path)
        self.assertEqual(code, 0)
        self.assertIn("skipped row", err)
        self.assertIn("2 denials", out)

    def test_no_arguments_errors(self):
        with self.assertRaises(SystemExit) as caught:
            main([])
        self.assertEqual(caught.exception.code, 2)

    def test_top_flag_limits_output(self):
        _, out, _ = self.run_cli(self.path, "--top", "1")
        self.assertIn("top codes (1 of 2)", out)


if __name__ == "__main__":
    unittest.main()
