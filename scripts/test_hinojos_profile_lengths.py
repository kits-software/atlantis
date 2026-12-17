import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import hinojos_profile_lengths as audit


TABLE = """PERFIL               ZONA          LONGITUD
GR-1    Pacil del Mal Tiempo     48 metros
GR-2    Pacil del Mal Tiempo     47 metros
GR-3    Pacil del Mal Tiempo     52 metros
GR-4    Pacil del Mal Tiempo     50 metros
GR-7    Pacil de Cardales        220 metros
GR-8    Pacil de Cardales        220 metros
TOTAL GEORADAR ........   637 metros

TE-1    Pacil del Mal Tiempo     54 metros
TE-2    Pacil del Mal Tiempo     54 metros
TE-5    Pacil de Cardales        72 metros
TE-6    Pacil de Cardales        72 metros
TOTAL TOMOGRAFÍA ELÉCTRICA .......    414 metros

MG-1    Pacil del Mal Tiempo     52 metros
MG-2    Pacil del Mal Tiempo     52 metros
MG-3    Pacil del Mal Tiempo     52 metros
MG-4    Pacil del Mal Tiempo     50 metros
MG-7    Pacil de Cardales        220 metros
MG-8    Pacil de Cardales        210 metros
TOTAL MAGNETOMETRÍA ........    636 metros

Tabla I.- Resumen de las medidas realizadas con cada uno de los métodos
                y en cada zona
                                                                               -23-
\f"""
PLAN_1 = """Sección de resistividad del Perfil TE-1       Sección de resistividad del Perfil TE-2
Esquema de situación de los perfiles medidos
                                                    TE-1
                                                   TE-2
Resultados de las medidas en el Pacil del Mal Tiempo
                                                                   1 de 2
"""
PLAN_2 = """Esquema de situación de los perfiles medidos
Sección de resistividad del Perfil TE-5               TE-6
                                                    TE-5
Sección de resistividad del Perfil TE-6
Resultados de las medidas en el Pacil de Cardales
                                                                   2 de 2
"""


class ProfileTableTests(unittest.TestCase):
    def test_reads_all_profiles_and_keeps_published_discrepancy(self) -> None:
        profiles, methods = audit.parse_table(TABLE)
        self.assertEqual(len(profiles), 16)
        self.assertEqual(
            {name: (row["publishedTotalM"], row["listedProfileSumM"], row["publishedMinusListedM"])
             for name, row in methods.items()},
            {"georadar": (637, 637, 0), "electricalTomography": (414, 252, 162), "magnetometry": (636, 636, 0)},
        )
        self.assertEqual([row["lengthM"] for row in profiles],
                         [48, 47, 52, 50, 220, 220, 54, 54, 72, 72, 52, 52, 52, 50, 220, 210])

    def test_rejects_missing_profile(self) -> None:
        with self.assertRaisesRegex(ValueError, "expected 19 profile and subtotal lines"):
            audit.parse_table(TABLE.replace("TE-5    Pacil de Cardales        72 metros\n", ""))

    def test_rejects_duplicate_profile_even_when_row_count_is_unchanged(self) -> None:
        with self.assertRaisesRegex(ValueError, "expected TE-6"):
            audit.parse_table(TABLE.replace("TE-6", "TE-5"))

    def test_rejects_duplicate_subtotal(self) -> None:
        with self.assertRaisesRegex(ValueError, "expected TOTAL TOMOGRAFÍA ELÉCTRICA"):
            audit.parse_table(TABLE.replace("TOTAL TOMOGRAFÍA ELÉCTRICA", "TOTAL GEORADAR"))

    def test_rejects_modified_unit_zone_or_printed_page(self) -> None:
        for original, changed in (
            ("72 metros", "72 km"),
            ("TE-1    Pacil del Mal Tiempo", "TE-1    Pacil de Cardales"),
            ("-23-", "-26-"),
        ):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                audit.parse_table(TABLE.replace(original, changed, 1))


class PlanReconciliationTests(unittest.TestCase):
    def test_compares_both_standalone_plans_by_zone(self) -> None:
        with patch.object(audit, "extract_pdf", side_effect=[TABLE, PLAN_1, PLAN_2]):
            result = audit.build()["electricalPlanReconciliation"]
        for key, ids in (("plano1", ["TE-1", "TE-2"]), ("plano2", ["TE-5", "TE-6"])):
            with self.subTest(plan=key):
                group = result[key]
                self.assertEqual(group["tableIIds"], ids)
                expected = {"ids": ids, "tableOnlyIds": [], "planOnlyIds": []}
                self.assertEqual(group["resistivitySectionTitles"], expected)
                self.assertEqual(group["otherPlanTextLabels"], expected)

    def test_rejects_missing_section_title(self) -> None:
        with self.assertRaisesRegex(ValueError, "two distinct section title"):
            audit.parse_plan(PLAN_1.replace("Sección de resistividad del Perfil TE-1", ""),
                             "1 de 2", audit.MAL_TIEMPO)

    def test_rejects_duplicate_label(self) -> None:
        duplicated = PLAN_1.replace("\n                                                   TE-2", "\nTE-1")
        with self.assertRaisesRegex(ValueError, "two distinct other text"):
            audit.parse_plan(duplicated, "1 de 2", audit.MAL_TIEMPO)

    def test_rejects_wrong_sheet(self) -> None:
        with self.assertRaisesRegex(ValueError, "Could not identify Plano 1 de 2"):
            audit.parse_plan(PLAN_1.replace("1 de 2", "2 de 2"), "1 de 2", audit.MAL_TIEMPO)

    def test_exposes_changed_well_formed_id_without_merging_roles(self) -> None:
        changed = PLAN_1.replace("Sección de resistividad del Perfil TE-1", "Sección de resistividad del Perfil TE-3")
        with patch.object(audit, "extract_pdf", side_effect=[TABLE, changed, PLAN_2]):
            result = audit.build()["electricalPlanReconciliation"]["plano1"]
        self.assertEqual(result["resistivitySectionTitles"], {
            "ids": ["TE-2", "TE-3"], "tableOnlyIds": ["TE-1"], "planOnlyIds": ["TE-3"],
        })
        self.assertEqual(result["otherPlanTextLabels"]["ids"], ["TE-1", "TE-2"])


class SourceBoundaryTests(unittest.TestCase):
    def test_modified_source_bytes_are_rejected_before_pdftotext(self) -> None:
        original = b"%PDF-1.0\noriginal\n"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.pdf"
            path.write_bytes(original.replace(b"original", b"modified"))
            with patch.object(audit.subprocess, "run") as pdftotext:
                with self.assertRaisesRegex(ValueError, "identity check failed: fixture.pdf"):
                    audit.extract_pdf(path, hashlib.sha256(original).hexdigest(), 1)
                pdftotext.assert_not_called()

    def test_check_rejects_missing_and_modified_json_without_writing(self) -> None:
        result = {"publishedTotalM": 414, "listedProfileSumM": 252}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.json"
            with self.assertRaises(FileNotFoundError):
                audit.write_or_check(path, result, check=True)
            self.assertFalse(path.exists())
            audit.write_or_check(path, result, check=False)
            audit.write_or_check(path, result, check=True)
            modified = path.read_bytes().replace(b"414", b"252")
            path.write_bytes(modified)
            with self.assertRaisesRegex(ValueError, "differs from source extraction"):
                audit.write_or_check(path, result, check=True)
            self.assertEqual(path.read_bytes(), modified)


if __name__ == "__main__":
    unittest.main()
