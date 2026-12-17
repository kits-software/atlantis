"""Source identity, transcription and inference boundaries for the water comparison."""
import copy
import unittest

import strata as s


class WaterComparison(unittest.TestCase):
    def setUp(self):
        self.data = s.packet()

    def test_fragment_and_basal_contact_different(self):
        old,fig = self.data["bore39"],self.data["figure"]
        result = s.comparison(old,fig)
        self.assertEqual(result["impliedHeadsM"],[3.6]*8)
        self.assertEqual(result["differenceM"],0.6)
        self.assertEqual(result["distancesM_CentralLowHigh"]["39 to M7,8"],[37.0,31.4,43.3])
        self.assertFalse(result["commonDatumProven"])
        old["sherds"][-1][0] = old["baseDepth"]
        with self.assertRaises(ValueError):
            s.comparison(old,fig)

    def test_inset_scale_not_section(self):
        self.data["figure"]["scaleBar"][2] = 200
        with self.assertRaises(ValueError):
            s.comparison(self.data["bore39"],self.data["figure"])

    def test_discontinuous_sequences(self):
        result = s.measure(s.validated(self.data))
        self.assertEqual(result["countTransectB"],14)
        self.assertEqual(result["G2"]["printedSeparationYears"],5140)
        self.assertEqual(result["G2"]["spacingCm"],12)
        self.assertEqual(result["printedEndpointGapsYears"],{
            "M7_to_M1":1666,"G6_to_M1":816,"M1_to_G2":380,
            "M4_upper_charcoal_older_than_deeper_leaf":469})
        self.assertTrue(result["adjacentRawAgeReversals"][0]["printedCalendarOverlap"])

    def test_transcription_is_not_interpolation(self):
        for index,col,value in [(2,3,6.40),(4,2,2.7),(1,0,"UBA31182"),(17,4,"Wood"),
                                (6,3,float("nan")),(5,6,0),(7,7,-310)]:
            data = copy.deepcopy(self.data)
            data["assays"][index][col] = value
            with self.assertRaises(ValueError):
                s.validated(data)
        self.data["depthSupplement"] = {}
        with self.assertRaises(ValueError):
            s.validated(self.data)


if __name__=="__main__":
    unittest.main()
