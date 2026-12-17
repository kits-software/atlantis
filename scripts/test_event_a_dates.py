import math
import unittest

from event_a_dates import Shell, compatibility, parse_rows, report, rows_from_pdf


class EventADates(unittest.TestCase):
    def test_identical_ages_and_common_shift(self):
        samples = [Shell(str(i), -1.0, str(i), 4000, 40, 3900, 4200) for i in range(3)]
        result = compatibility(samples)
        self.assertEqual(result["T"], 0)
        self.assertEqual(result["tail"], 1)
        changed = [s._replace(age=s.age + i * 75) for i, s in enumerate(samples)]
        self.assertEqual(compatibility(changed), compatibility([s._replace(age=s.age - 108) for s in changed]))
        self.assertAlmostEqual(compatibility(changed)["T"], 2 * (75 / 40)**2, places=4)

    def test_known_chi_square_tails(self):
        from event_a_dates import survival
        for df, critical in [(2, 5.991465), (3, 7.814728), (4, 9.487729), (5, 11.070498)]:
            self.assertAlmostEqual(survival(critical, df), 0.05, places=6)
        with self.assertRaises(ValueError):
            survival(math.nan, 3)

    def test_unverified_rows_are_rejected(self):
        for text in ("", "S7 −8 m B-285002 4040 ± 0 1.3 3635–4231 100 ± 100"):
            with self.assertRaises(ValueError):
                parse_rows(text)

    def test_checked_in_comparison(self):
        import json
        from event_a_dates import OUTPUT
        rows = rows_from_pdf()
        self.assertEqual([s.core for s in rows], ["S7", "S9", "S11", "PN", "ML"])
        self.assertEqual(len({s.lab for s in rows}), 5)
        current = report(rows)
        self.assertEqual(current, json.loads(OUTPUT.read_text()))
        self.assertEqual(current["publishedIntersectionCalBP"], [4066, 3931])
        self.assertEqual(current["separationFromValencinaWindowYears"], 83)
        geometry = current["s1Extension"]["conditionalGeometry"]
        self.assertGreater(min(geometry["distancesToClaimedRectangleCenterM"]), geometry["rectangleHalfDiagonalM"])
        self.assertEqual(current["s1Extension"]["sixReportedAges"]["df"], 5)
        self.assertGreater(current["allFive"]["T"], current["dropS11andML"]["T"])
        self.assertGreater(current["addedIndependentScatter"]["100"]["tail"], 0.05)


if __name__ == "__main__":
    unittest.main()
