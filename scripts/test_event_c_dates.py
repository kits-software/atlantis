import json
import unittest
from fractions import Fraction
from itertools import combinations

from event_c_dates import (
    CERTIFICATE,
    OUTPUT,
    Shell,
    calendar_year,
    marginal_overlap,
    parse_rows,
    report,
    rows_from_pdf,
    s7_certificate_comparison,
)

EXPECTED = [
    Shell("S7", -2.5, "B-285000", 3370, 40, 2826, 3359),
    Shell("S11", -7.0, "D-AMS 002422", 3596, 60, 3073, 3669),
    Shell("MT1", -1.0, "D-AMS-1217-179", 3233, 26, 2717, 3203),
    Shell("MT3", -2.0, "D-AMS-1217-180", 3398, 27, 2858, 3376),
]
TABLE = """MT2 is described elsewhere on this synthetic page.
Table 2
  S7    −2.5 m   B-285000        3370 ± 40   0.1  2826–3359   100 ± 100
  S7    −8 m     B-285002        4040 ± 40   1.3  3635–4231   100 ± 100
  S11   −7 m     D-AMS 002422    3596 ± 60  −4.6  3073–3669   100 ± 100
  MT3   −2 m     D-AMS-1217-180  3398 ± 27   3.8  2858–3376   100 ± 100
  MT1   −1 m     D-AMS-1217-179  3233 ± 26  −1.7  2717–3203   100 ± 100
  M2    −0.70 m  R-2279 (1)      3679 ± 48   –   3210–3766   100 ± 100
"""


class EventCDates(unittest.TestCase):
    def test_selects_exact_lab_ids_instead_of_all_dates_from_the_cores(self):
        self.assertEqual(parse_rows(TABLE), EXPECTED)
        self.assertEqual(rows_from_pdf(), EXPECTED)

    def test_invalid_or_changed_table_fails_closed(self):
        s7 = TABLE.splitlines()[2]
        cases = (
            (TABLE.replace("Table 2", "Table 3"), "Cannot locate Table 2"),
            (TABLE.replace("B-285000", "B-285009"), "Missing selected Table 2 rows: S7"),
            (TABLE + s7, "duplicate"),
            (TABLE.replace("3370 ± 40", "3370 ± 0"), "Unusable"),
            (TABLE.replace("2826–3359", "3359–2826"), "Unusable"),
            (TABLE.replace("MT3   −2 m", "MT4   −2 m"), "Unusable"),
            (TABLE.replace("100 ± 100", "100 ± 0", 1), "Cannot parse"),
            (TABLE.replace("M2    −0.70 m", "MT2   −0.70 m"), "contains an MT2 row"),
        )
        for bad_table, error in cases:
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                parse_rows(bad_table)

    def test_calendar_conversion_crosses_no_year_zero(self):
        self.assertEqual(calendar_year(0), "1950 CE")
        self.assertEqual(calendar_year(1949), "1 CE")
        self.assertEqual(calendar_year(1950), "1 BCE")
        self.assertEqual(calendar_year(1951), "2 BCE")

    def test_overlap_uses_endpoints_not_union(self):
        overlap = {"calBP": [3203, 3073], "calendar": ["1254 BCE", "1124 BCE"]}
        self.assertEqual(marginal_overlap(EXPECTED), overlap)
        self.assertEqual(marginal_overlap(EXPECTED[1:]), overlap)
        s7, s11 = EXPECTED[:2]
        self.assertEqual(marginal_overlap([s7, s11._replace(youngCalBP=3360)]), {"calBP": [], "calendar": []})
        self.assertEqual(marginal_overlap([s7, s11._replace(youngCalBP=3359)])["calBP"], [3359, 3359])

    def test_certificate_comparison_keeps_both_depths(self):
        certificate = json.loads(CERTIFICATE.read_text(encoding="utf-8"))
        s7 = EXPECTED[0]
        comparison = s7_certificate_comparison(s7, certificate)
        self.assertEqual(comparison["certificate"], "oct.pdf")
        self.assertEqual(comparison["submittedDepthCm"], [300, 325])
        self.assertEqual(comparison["table2DepthCm"], 250)
        self.assertTrue(comparison["depthConflict"])

        assay = certificate["assays"]["285000"]
        assay["depthCm"] = [325, 300]
        with self.assertRaisesRegex(ValueError, "submitted depths"):
            s7_certificate_comparison(s7, certificate)
        assay["depthCm"] = [300, 325]
        assay["conventionalBP"] = [2960, 40]
        with self.assertRaisesRegex(ValueError, "certificate match"):
            s7_certificate_comparison(s7, certificate)

    def test_conventional_statistic_against_pairwise_weighted_differences(self):
        certificate = json.loads(CERTIFICATE.read_text(encoding="utf-8"))
        data = report(EXPECTED, certificate)
        for label, rows, tails in (
            ("allFour", EXPECTED, [9.2720752e-9, 0.14052076]),
            ("withoutS7", EXPECTED[1:], [2.3509919e-9, 0.066215755]),
        ):
            observed = data[label]["conventionalCommonAge"]
            for key, scatter, tail in zip(("labErrorsOnly", "plus100IndependentScatter"), (0, 100), tails):
                with self.subTest(sample=label, scatter=scatter):
                    weights = [Fraction(1, r.sigma**2 + scatter**2) for r in rows]
                    pairwise = sum(
                        wi * wj * (ri.age - rj.age)**2
                        for (ri, wi), (rj, wj) in combinations(zip(rows, weights), 2)
                    )
                    self.assertAlmostEqual(observed[key]["T"], float(pairwise / sum(weights)), places=6)
                    self.assertEqual(observed[key]["df"], len(rows) - 1)
                    self.assertAlmostEqual(observed[key]["tail"] / tail, 1.0, places=7)

    def test_saved_report_matches_pinned_inputs(self):
        certificate = json.loads(CERTIFICATE.read_text(encoding="utf-8"))
        computed = report(rows_from_pdf(), certificate)
        self.assertEqual(computed, json.loads(OUTPUT.read_text(encoding="utf-8")))
        self.assertFalse(computed["mt2"]["inTable2"])
        calibration = computed["publishedCalibration"]
        self.assertNotEqual(calibration["table2Caption"]["program"], calibration["methodsPrintedPage27"]["program"])
        self.assertFalse(calibration["actualRunVerified"])


if __name__ == "__main__":
    unittest.main()
