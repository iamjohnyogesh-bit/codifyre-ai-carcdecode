import unittest

from carcdecode import codes as carc
from carcdecode import rarc as remarks


class CarcTableTests(unittest.TestCase):
    def test_table_is_not_empty(self):
        self.assertGreater(len(carc.CARC_TABLE), 60)

    def test_every_entry_is_complete(self):
        for code in carc.CARC_TABLE.values():
            self.assertTrue(code.description.strip(), code.label)
            self.assertTrue(code.fix.strip(), code.label)
            self.assertIn(code.category, carc.CATEGORIES, code.label)

    def test_labels_are_unique(self):
        labels = [code.label for code in carc.CARC_TABLE.values()]
        self.assertEqual(len(labels), len(set(labels)))

    def test_well_known_codes_are_present(self):
        for label in ("CO-197", "CO-16", "CO-97", "CO-45", "CO-29", "PR-1", "PR-2", "PR-3"):
            self.assertIn(label, carc.CARC_TABLE, label)

    def test_lookup_accepts_bare_code(self):
        self.assertEqual(carc.lookup("197").label, "CO-197")

    def test_lookup_accepts_lowercase_and_spaces(self):
        self.assertEqual(carc.lookup(" co-197 ").label, "CO-197")
        self.assertEqual(carc.lookup("co197").label, "CO-197")

    def test_lookup_finds_patient_responsibility_group(self):
        self.assertEqual(carc.lookup("PR-1").category, "patient_responsibility")

    def test_lookup_finds_other_adjustment_group(self):
        self.assertEqual(carc.lookup("OA-23").category, "coordination")

    def test_lookup_unknown_returns_none(self):
        self.assertIsNone(carc.lookup("ZZ-99"))
        self.assertIsNone(carc.lookup(""))

    def test_all_codes_is_sorted(self):
        listed = carc.all_codes()
        self.assertEqual(len(listed), len(carc.CARC_TABLE))
        self.assertEqual(listed[0].group, "CO")

    def test_categories_have_labels(self):
        for category in carc.CATEGORIES:
            self.assertIn(category, carc.CATEGORY_LABEL)

    def test_authorization_codes_are_categorised(self):
        self.assertEqual(carc.lookup("197").category, "authorization")
        self.assertEqual(carc.lookup("15").category, "authorization")

    def test_timely_filing_code(self):
        self.assertEqual(carc.lookup("29").category, "timely_filing")

    def test_bad_category_rejected(self):
        with self.assertRaises(ValueError):
            carc.Code("9", "x", "nonsense", "y")


class RarcTableTests(unittest.TestCase):
    def test_table_is_not_empty(self):
        self.assertGreater(len(remarks.RARC_TABLE), 20)

    def test_every_entry_is_complete(self):
        for code in remarks.RARC_TABLE.values():
            self.assertTrue(code.description.strip(), code.code)
            self.assertTrue(code.fix.strip(), code.code)
            self.assertIn(code.category, carc.CATEGORIES, code.code)

    def test_lookup_accepts_loose_input(self):
        self.assertEqual(remarks.lookup("n130").code, "N130")
        self.assertEqual(remarks.lookup("N-130").code, "N130")

    def test_lookup_unknown(self):
        self.assertIsNone(remarks.lookup("N999"))
        self.assertIsNone(remarks.lookup(""))

    def test_well_known_remarks(self):
        for code in ("N30", "N575", "MA130", "M127", "N522"):
            self.assertIn(code, remarks.RARC_TABLE, code)

    def test_remark_group_is_marked(self):
        self.assertEqual(remarks.lookup("N575").group, "RARC")


if __name__ == "__main__":
    unittest.main()
