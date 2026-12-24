from __future__ import annotations

import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "agent" / "check_custom_id.py"


def write_minimal_dbc(path: Path, ids: list[int]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = bytearray(b"WDBC")
    data += struct.pack("<4I", len(ids), 1, 4, 1)
    for record_id in ids:
        data += struct.pack("<I", record_id)
    data += b"\0"
    path.write_bytes(bytes(data))


class CheckCustomIdTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        write_minimal_dbc(self.root / "dbc" / "Item.dbc", [90001, 90050])
        inventory = """# Test inventory

<a id="ids-propios"></a>
### Identificadores propios

| Dominio / tabla o DBC | IDs o rangos | Uso / propietario | Fuente | Contrato y evidencia |
|---|---|---|---|---|
| `item_template` / `Item.dbc` | `90001` | Test item | test | test |
| `item_template` / `Item.dbc` | `90010`–`90020` | Range | test | test |
| `quest_template` | `90030-90040` | Plain range only in IDs cell | test | test |
| `quest_template` | `90050`–`90055`, `90060`-`90065` | Multi-range | test | test |

<a id="bloques-reservados"></a>
### Bloques reservados (ADR-0008)

| Dominio | Bloque | Propietario | Estado | Notas |
|---|---|---|---|---|
| `item_template` | `90100-90199` | Test feature | reserved | alternate range syntax |
| `quest_template` | `77000`–`77099` | Old feature | retired | retired block |

<a id="ids-externos"></a>
### Identificadores de módulos externos

| Dominio / tabla | IDs o rangos | Propietario / uso | Fuente y relación |
|---|---|---|---|
| `creature_template` | `390011`, `601072` | External module | test |
| `gossip_menu` / textos | `61072`–`61074` | External gossip | test |

<a id="registros-modificados"></a>
### Registros existentes modificados

| Dominio | IDs | Modificación | Fuente |
|---|---|---|---|
| `spell` / `trainer_spell` | `35395` | Existing spell modified | test |

<a id="external"></a>
### Identificadores externos
"""
        (self.root / "docs" / "project").mkdir(parents=True)
        (self.root / "docs" / "project" / "CUSTOM-CONTENT.md").write_text(
            inventory, encoding="utf-8"
        )
        sql_dir = self.root / "data" / "sql" / "custom"
        sql_dir.mkdir(parents=True)
        (sql_dir / "test.sql").write_text(
            "INSERT INTO test_table VALUES (90500);\n", encoding="utf-8"
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args, "--repo-root", str(self.root)],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_dbc_and_inventory_are_occupied(self) -> None:
        for record_id in ("90001", "90015"):
            result = self.run_cli("check", "--domain", "item_template", "--id", record_id, "--json")
            self.assertEqual(result.returncode, 1, result.stderr)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["status"], "OCCUPIED")
            self.assertTrue(payload["strong_occupied"])

    def test_spellitemenchantment_dbc_domain(self) -> None:
        write_minimal_dbc(self.root / "dbc" / "SpellItemEnchantment.dbc", [3900])
        result = self.run_cli(
            "check", "--domain", "spellitemenchantment_dbc", "--id", "3900", "--json"
        )
        self.assertEqual(result.returncode, 1, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["status"], "OCCUPIED")
        self.assertTrue(payload["strong_occupied"])

    def test_itemlimitcategory_dbc_domain(self) -> None:
        write_minimal_dbc(self.root / "dbc" / "ItemLimitCategory.dbc", [100])
        result = self.run_cli(
            "check", "--domain", "itemlimitcategory_dbc", "--id", "100", "--json"
        )
        self.assertEqual(result.returncode, 1, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["status"], "OCCUPIED")
        self.assertTrue(payload["strong_occupied"])

    def test_sql_only_mention_is_review_status(self) -> None:
        result = self.run_cli("check", "--domain", "item_template", "--id", "90500", "--json")
        self.assertEqual(result.returncode, 1, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["status"], "MENTION FOUND (REVIEW)")
        self.assertTrue(payload["evidence"]["sql"])

    def test_reserved_block_and_free_id(self) -> None:
        reserved = self.run_cli("check", "--domain", "item_template", "--id", "90150", "--json")
        self.assertEqual(reserved.returncode, 1, reserved.stderr)
        self.assertEqual(json.loads(reserved.stdout)["status"], "RESERVED")

        free = self.run_cli("check", "--domain", "item_template", "--id", "90250", "--json")
        self.assertEqual(free.returncode, 0, free.stderr)
        self.assertEqual(json.loads(free.stdout)["status"], "NO EVIDENCE FOUND")

    def test_suggest_skips_reserved_block(self) -> None:
        result = self.run_cli("suggest", "--domain", "item_template", "--size", "100", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["block"], {"start": 90200, "end": 90299})

    def test_external_and_modified_records_are_strong_evidence(self) -> None:
        cases = (
            ("creature_template", "390011"),
            ("creature_template", "601072"),
            ("gossip", "61073"),
            ("spell_dbc", "35395"),
        )
        for domain, record_id in cases:
            with self.subTest(domain=domain, record_id=record_id):
                result = self.run_cli(
                    "check", "--domain", domain, "--id", record_id, "--json"
                )
                self.assertEqual(result.returncode, 1, result.stderr)
                payload = json.loads(result.stdout)
                self.assertEqual(payload["status"], "OCCUPIED")
                self.assertTrue(payload["strong_occupied"])
                self.assertTrue(payload["evidence"]["inventory"])

    def test_range_formats_and_retired_block(self) -> None:
        cases = (
            ("item_template", "90012"),
            ("item_template", "90015"),
            ("quest_template", "90035"),
            ("quest_template", "90052"),
            ("quest_template", "90064"),
        )
        for domain, record_id in cases:
            with self.subTest(domain=domain, record_id=record_id):
                result = self.run_cli(
                    "check", "--domain", domain, "--id", record_id, "--json"
                )
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertEqual(json.loads(result.stdout)["status"], "OCCUPIED")

        retired = self.run_cli(
            "check", "--domain", "quest_template", "--id", "77050", "--json"
        )
        self.assertEqual(retired.returncode, 1, retired.stderr)
        self.assertEqual(json.loads(retired.stdout)["status"], "RETIRED")

    def test_range_check_and_extra_search(self) -> None:
        ranged = self.run_cli(
            "check", "--domain", "item_template", "--range", "90014-90016", "--json"
        )
        self.assertEqual(ranged.returncode, 1, ranged.stderr)
        payload = json.loads(ranged.stdout)
        self.assertTrue(payload["evidence"]["inventory"])

        extra = self.root / "extra" / "module.sql"
        extra.parent.mkdir()
        extra.write_text("SELECT 90999;\n", encoding="utf-8")
        result = self.run_cli(
            "check",
            "--domain",
            "item_template",
            "--id",
            "90999",
            "--extra-search",
            "extra",
            "--json",
        )
        self.assertEqual(result.returncode, 1, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["status"], "MENTION FOUND (REVIEW)")
        self.assertTrue(payload["evidence"]["extra"])

    def test_malformed_reserved_row_warns_and_missing_dbc_warns_on_suggest(self) -> None:
        inventory = self.root / "docs" / "project" / "CUSTOM-CONTENT.md"
        text = inventory.read_text(encoding="utf-8")
        text = text.replace(
            "<a id=\"ids-externos\"></a>",
            "| `item_template` | | Broken | reserved | malformed |\n\n<a id=\"ids-externos\"></a>",
        )
        inventory.write_text(text, encoding="utf-8")
        malformed = self.run_cli(
            "check", "--domain", "item_template", "--id", "90250", "--json"
        )
        self.assertEqual(malformed.returncode, 0, malformed.stderr)
        self.assertTrue(
            any("empty IDs" in warning for warning in json.loads(malformed.stdout)["warnings"])
        )

        (self.root / "dbc" / "Item.dbc").unlink()
        missing = self.run_cli(
            "suggest", "--domain", "item_template", "--size", "100", "--json"
        )
        self.assertEqual(missing.returncode, 0, missing.stderr)
        self.assertTrue(
            any("Tracked DBC not found" in warning for warning in json.loads(missing.stdout)["warnings"])
        )


if __name__ == "__main__":
    unittest.main()
