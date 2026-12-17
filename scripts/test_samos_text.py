import json
import unittest

import samos_text as samos


class SamosTextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.replay = samos.render().encode("utf-8")
        cls.report = json.loads(cls.replay)

    def test_exact_replay_and_witness_lineage(self):
        self.assertEqual(self.replay, samos.OUT.read_bytes())
        witnesses = {**self.report["text"], **self.report["editionComparison"]}
        expected = {
            "Herodotus": ("tlg0016", "grc2", "03836a4c33ad93a72391bac4bb945137752fefd2a3ae2e954b631f1ee1f39ada"),
            "Pausanias": ("tlg0525", "grc2", "6ceb113398cedf4814c9181a6f54c58db465c4943c80443f61fc6e225628b18f"),
            "Strabo": ("tlg0099", "grc2", "69d7a3865c633e8c85008ed8e6ec211cc664ddbed9d15d6e4ea31458937ef95a"),
            "StraboHamiltonFalconer": ("tlg0099", "eng4", "9323f71d6802b1987eefe1787e89491e6b194b435b73316cb7d2e8684e36ca69"),
        }
        self.assertEqual(set(witnesses), set(expected))
        for author, (work, edition, digest) in expected.items():
            with self.subTest(author=author):
                witness = witnesses[author]
                self.assertEqual(witness["perseusCommit"], "91595f89e15b4d3000cd93efcf8990720c8be2b9")
                self.assertEqual(witness["path"], f"data/{work}/tlg001/{work}.tlg001.perseus-{edition}.xml")
                self.assertEqual(witness["fileSha256"], digest)
                for check in witness["checks"].values():
                    offsets = check["startTokens0"]
                    self.assertEqual(len(offsets), len(check["anchors"]))
                    self.assertEqual(sorted(set(offsets)), offsets)

    def test_voyage_profit_and_dedication_are_distinct(self):
        checks = self.report["text"]["Herodotus"]["checks"]
        voyage = checks["4.152.1–2"]
        self.assertIn("τῆς ναύκληρος ἦν Κωλαῖος", voyage["anchors"])
        self.assertIn("γλιχόμενοι Αἰγύπτου", voyage["anchors"])
        self.assertIn("no Egyptian landfall", voyage["reading"])
        profit = checks["4.152.3"]
        self.assertIn("μετά γε Σώστρατον τὸν Λαοδάμαντος Αἰγινήτην", profit["anchors"])
        self.assertIn("cargo is not named", profit["reading"])
        dedication = checks["4.152.4"]
        self.assertEqual(dedication["anchors"][0], "οἱ δὲ Σάμιοι")
        self.assertEqual(dedication["absentTokenPrefixes"], ["κωλαι"])
        self.assertIn("τὴν δεκάτην τῶν ἐπικερδίων ἐξελόντες ἓξ τάλαντα", dedication["anchors"])
        self.assertIn("τρεῖς χαλκέους κολοσσοὺς ἑπταπήχεας", dedication["anchors"])
        self.assertIn("τοῖσι γούνασι ἐρηρεισμένους", dedication["anchors"])
        self.assertIn("not a stated weight", dedication["reading"])

    def test_tradition_split_and_settlement_chronology(self):
        checks = self.report["text"]["Herodotus"]["checks"]
        self.assertIn("ταῦτα δὲ Θηραῖοι λέγουσι", checks["4.154"]["anchors"])
        self.assertIn("τὰ περὶ Βάττον οὐδαμῶς ὁμολογέουσι Θηραίοισι", checks["4.154"]["anchors"])
        self.assertIn("ἐς Πλατέαν νῆσον", checks["4.151"]["anchors"])
        self.assertIn("ὡς καὶ πρότερον εἰρέθη", checks["4.156"]["anchors"])
        self.assertIn("ἐστὶ Βλατέα", checks["4.156"]["anchors"])
        self.assertIn("ταύτην οἰκέοντες δύο ἔτεα", checks["4.157"]["anchors"])
        self.assertEqual(checks["4.158"]["anchors"][:2],
                         ["τοῦτον οἴκεον τὸν χῶρον ἓξ ἔτεα", "ἑβδόμῳ δὲ σφέας ἔτει"])
        self.assertIn("not nine full years", checks["4.158"]["reading"])

    def test_amasis_and_olympia_do_not_supply_samian_provenance(self):
        amasis = self.report["text"]["Herodotus"]["checks"]["2.182"]
        self.assertIn("εἰκόνας ἑωυτοῦ διφασίας ξυλίνας", amasis["anchors"])
        self.assertIn("Πολυκράτεος τοῦ Αἰάκεος", amasis["anchors"])
        pausanias = self.report["text"]["Pausanias"]["checks"]
        self.assertIn("Ταρτήσσιος χαλκὸς λόγῳ τῷ Ἠλείων", pausanias["6.19.2"]["anchors"])
        self.assertIn("οὐκ οἶδα", pausanias["6.19.2"]["anchors"])
        self.assertIn("στόμασιν ἐς θάλασσαν κατερχόμενον δυσὶ", pausanias["6.19.3"]["anchors"])
        inscription = pausanias["6.19.4"]
        self.assertIn("πεντακόσια εἴη τάλαντα", inscription["anchors"])
        self.assertIn("Μύρωνα εἶναι καὶ τὸν Σικυωνίων δῆμον", inscription["anchors"])
        self.assertEqual(inscription["absentTokenPrefixes"], ["ταρτησ"])

    def test_strabo_separates_quotation_prose_and_editorial_note(self):
        strabo = self.report["text"]["Strabo"]["checks"]
        self.assertIn("δυεῖν δὲ οὐσῶν ἐκβολῶν τοῦ ποταμοῦ", strabo["3.2.11"]["anchors"])
        self.assertIn("παρὰ παγὰς ἀπείρονας ἀργυρορίζους", strabo["3.2.11 quotation"]["anchors"])
        self.assertEqual(strabo["3.2.11 quotation"]["absentTokenPrefixes"], ["εκβολ", "στομα", "πολι"])
        for locator in ("3.1.7", "3.2.7"):
            self.assertEqual(strabo[locator]["absentTokenPrefixes"], ["ταρτησ"])
        self.assertEqual(strabo["3.2.14"]["absentTokenPrefixes"], ["καρτηι"])
        self.assertIn("ἔνιοι δὲ Ταρτησσὸν τὴν νῦν Καρτηίαν προσαγορεύουσι",
                      strabo["3.2.14 editorial note"]["anchors"])
        english = self.report["editionComparison"]["StraboHamiltonFalconer"]["checks"]["3.2.14"]
        self.assertIn("Some writers are of opinion that Tartessus is the present Carteia", english["anchors"])

    def test_negative_assertion_rejects_an_in_scope_form(self):
        with self.assertRaisesRegex(ValueError, "purportedly absent forms"):
            samos.limited_reading("Γάδειρα Καρτηίᾳ", "", ["Γάδειρα"], "καρτηι")


if __name__ == "__main__":
    unittest.main()
