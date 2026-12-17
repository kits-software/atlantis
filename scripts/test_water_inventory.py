from copy import deepcopy
from hashlib import sha256
import json
import unittest

import water_inventory as inventory


def point_response():
    name = "wells.json"
    schema = inventory.field_schema(inventory.FIELDS[name])
    return {
        "geometryType": "esriGeometryPoint",
        "spatialReference": {"wkid": 25830, "latestWkid": 25830},
        "fields": [{"name": field, "type": kind} for field, kind in schema.items()],
        "features": [{"attributes": {"OBJECTID": 1, "toponimia": "Fixture", "DES_PRO": "Fixture",
                                     "Municipio": "Fixture", "DES_NAT": "Pozo", "DES_UTI": "Industrial"},
                      "geometry": {"x": 1, "y": 2}}],
    }


class WaterInventoryTests(unittest.TestCase):
    def test_published_replay(self):
        result = inventory.build()
        self.assertEqual(result, json.loads(inventory.OUT.read_bytes()))
        self.assertEqual(result["inputsSha256"], sha256(inventory.INPUTS.read_bytes()).hexdigest())
        self.assertEqual(result["completeness"]["joinedRows"], 581)
        self.assertEqual(sum(result["declarationCounts"].values()), 581)
        self.assertEqual(result["declarationCounts"]["MM + T"], 16)
        self.assertEqual([row["code"] for row in result["sanlucarDeBarrameda"]["records"]],
                         ["11-032-01", "11-032-02"])
        self.assertEqual({row["code"]: row["nature"] for row in result["positiveControls"]}, inventory.CONTROLS)
        self.assertLess(result["cardAlignment"]["maxResidualM"], 0.001)
        self.assertEqual(result["bonanzaStation"]["differencesM"]["chartZero2018AboveGaugePortZero"], 0.242)
        self.assertEqual(result["attribution"], inventory.ATTRIBUTION)

    def test_integrity_rejects_tampering(self):
        expected = sha256(b"original").hexdigest()
        self.assertEqual(inventory.verify_blob(b"original", expected, "fixture"), b"original")
        with self.assertRaisesRegex(ValueError, "source digest changed"):
            inventory.verify_blob(b"changed", expected, "fixture")
        with self.assertRaisesRegex(ValueError, "Duplicate JSON key"):
            inventory.decode(b'{"count":581,"count":580}')

    def test_rejects_duplicate_wrong_crs_and_truncated_response(self):
        for defect, message in (("duplicate", "duplicate OBJECTID"), ("crs", "unexpected CRS"),
                                ("truncated", "incomplete ArcGIS response"), ("schema", "invalid attributes")):
            with self.subTest(defect=defect):
                sample = point_response()
                if defect == "duplicate":
                    sample["features"].append(deepcopy(sample["features"][0]))
                elif defect == "crs":
                    sample["spatialReference"]["latestWkid"] = 25829
                elif defect == "truncated":
                    sample["exceededTransferLimit"] = True
                else:
                    del sample["features"][0]["attributes"]["Municipio"]
                with self.assertRaisesRegex(ValueError, message):
                    inventory.feature_rows(sample, "wells.json")

    def test_rejects_disagreement_across_queries(self):
        wells, _ = inventory.feature_rows(point_response(), "wells.json")
        attrs = {key: wells[1][key] for key in inventory.SHARED}
        types = {1: {**attrs, "OBJECTID": 1, "Codigo_Ca": "99-000-01", "Dec_AGMA": "MM + T"}}
        types[1]["Municipio"] = "Different municipality"
        with self.assertRaisesRegex(ValueError, "Shared geometry/declaration fields disagree"):
            inventory.join_inventory(wells, types, {}, 1)
        with self.assertRaisesRegex(ValueError, "Incomplete OBJECTID join"):
            inventory.join_inventory(wells, {}, {}, 1)


if __name__ == "__main__":
    unittest.main()
