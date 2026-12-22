from __future__ import annotations

import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

from lib.wdbc import DBCError, clone_records, read_dbc, write_dbc  # noqa: E402


def pack_dbc(records: list[tuple[int, ...]], field_count: int, strings: bytes = b"\0") -> bytes:
    record_size = field_count * 4
    payload = bytearray(b"WDBC")
    payload += struct.pack("<4I", len(records), field_count, record_size, len(strings))
    for values in records:
        if len(values) != field_count:
            raise ValueError("fixture field count mismatch")
        payload += struct.pack(f"<{field_count}I", *values)
    payload += strings
    return bytes(payload)


def write_fixture(path: Path, records: list[tuple[int, ...]], field_count: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(pack_dbc(records, field_count))


class WdbcLibraryTests(unittest.TestCase):
    def test_write_roundtrip_and_clone(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source.dbc"
            output = root / "output.dbc"
            write_fixture(
                source,
                [(10, 1, 2, 3), (20, 4, 5, 6)],
                4,
            )
            src = read_dbc(source, require_unique_first_field=True)
            self.assertEqual([key for key, _ in src.records], [10, 20])
            mapped = src.id_map()
            written = write_dbc(output, src.header, mapped, src.string_block)
            self.assertEqual([key for key, _ in written.records], [10, 20])
            self.assertEqual(Path(output).read_bytes(), source.read_bytes())

            result = clone_records(src, {30: 20})
            self.assertEqual(result.added, [30])
            self.assertEqual(result.records[30], struct.pack("<4I", 30, 4, 5, 6))

            skipped = clone_records(src, {10: 20})
            self.assertEqual(skipped.skipped, [10])
            replaced = clone_records(src, {10: 20}, replace_existing=True)
            self.assertEqual(replaced.replaced, [10])

    def test_read_rejects_bad_size_and_duplicates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bad = root / "bad.dbc"
            bad.write_bytes(b"WDBC" + struct.pack("<4I", 1, 1, 4, 10) + b"\0" * 10)
            with self.assertRaises(DBCError):
                read_dbc(bad)

            dup = root / "dup.dbc"
            write_fixture(dup, [(5, 1), (5, 2)], 2)
            self.assertEqual(len(read_dbc(dup).records), 2)
            with self.assertRaises(DBCError):
                read_dbc(dup, require_unique_first_field=True)


class DbcToolCliTests(unittest.TestCase):
    def run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPTS / "dbc_tool.py"), *args],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_info_list_show_compare_and_clone(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            left = root / "left.dbc"
            right = root / "right.dbc"
            write_fixture(left, [(10, 1, 2), (20, 3, 4)], 3)
            write_fixture(right, [(10, 1, 2), (20, 3, 9), (30, 5, 6)], 3)

            info = self.run_cli("info", str(left), "--json")
            self.assertEqual(info.returncode, 0, info.stderr)
            self.assertEqual(json.loads(info.stdout)["records"], 2)

            listed = self.run_cli("list", str(left), "--ids", "20", "--json")
            self.assertEqual(listed.returncode, 0, listed.stderr)
            payload = json.loads(listed.stdout)
            self.assertEqual(payload["records"][0]["fields"], [20, 3, 4])

            shown = self.run_cli("show", str(left), "--id", "20", "--json")
            self.assertEqual(shown.returncode, 0, shown.stderr)
            self.assertEqual(json.loads(shown.stdout)["matches"][0]["fields"], [20, 3, 4])

            compared = self.run_cli("compare", str(left), str(right), "--json")
            self.assertEqual(compared.returncode, 0, compared.stderr)
            diff = json.loads(compared.stdout)
            self.assertEqual(diff["added"], [30])
            self.assertEqual(diff["removed"], [])
            self.assertEqual(diff["changed"][0]["id"], 20)
            self.assertEqual(diff["changed"][0]["field_indices"], [2])

            failed = self.run_cli("compare", str(left), str(right), "--fail-on-diff")
            self.assertEqual(failed.returncode, 1)

            clone_out = root / "cloned.dbc"
            clone = self.run_cli(
                "clone",
                str(left),
                "--ids",
                "30",
                "--clone",
                "20",
                "--output",
                str(clone_out),
            )
            self.assertEqual(clone.returncode, 0, clone.stderr)
            self.assertEqual(read_dbc(clone_out).id_map()[30], struct.pack("<3I", 30, 3, 4))

            dry_run = self.run_cli(
                "clone",
                str(left),
                "--ids",
                "31",
                "--clone",
                "20",
                "--dry-run",
                "--json",
            )
            self.assertEqual(dry_run.returncode, 0, dry_run.stderr)
            payload = json.loads(dry_run.stdout)
            self.assertTrue(payload["dry_run"])
            self.assertEqual(payload["added"], [31])

            mapping = root / "mapping.csv"
            mapping.write_text("id,clone_id\n40,10\n", encoding="utf-8")
            mapped_out = root / "mapped.dbc"
            mapped = self.run_cli(
                "clone",
                str(left),
                "--mapping-csv",
                str(mapping),
                "--output",
                str(mapped_out),
                "--replace",
            )
            self.assertEqual(mapped.returncode, 0, mapped.stderr)
            self.assertEqual(read_dbc(mapped_out).id_map()[40], struct.pack("<3I", 40, 1, 2))

    def test_compare_rejects_invalid_layout_and_size_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            left = root / "left.dbc"
            right = root / "right.dbc"
            write_fixture(left, [(10, 1, 2, 3, 4)], 5)
            write_fixture(right, [(10, 1, 2, 3, 9)], 5)
            layout = root / "short-layout.json"
            layout.write_text(json.dumps(["ID", "A", "B", "C"]), encoding="utf-8")
            short_layout = self.run_cli(
                "compare", str(left), str(right), "--layout", str(layout)
            )
            self.assertEqual(short_layout.returncode, 2)
            self.assertIn("ERROR:", short_layout.stderr)
            self.assertNotIn("Traceback", short_layout.stderr)

            bigger = root / "bigger.dbc"
            write_fixture(bigger, [(10, 1, 2, 3, 4, 5)], 6)
            mismatch = self.run_cli("compare", str(left), str(bigger))
            self.assertEqual(mismatch.returncode, 2)
            self.assertIn("different field counts or record sizes", mismatch.stderr)

    def test_mixed_record_layout_uses_raw_hex(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            mixed = root / "CharBaseInfo.dbc"
            mixed.write_bytes(struct.pack("<4sIIII", b"WDBC", 1, 2, 2, 1) + b"\x02\x08\x00")
            listed = self.run_cli("list", str(mixed), "--json")
            self.assertEqual(listed.returncode, 0, listed.stderr)
            self.assertEqual(
                json.loads(listed.stdout)["records"][0]["fields"],
                {"raw_hex": "0208"},
            )
            layout = root / "layout.json"
            layout.write_text(json.dumps(["A", "B"]), encoding="utf-8")
            bad_layout = self.run_cli("show", str(mixed), "--id", "2050", "--layout", str(layout))
            self.assertEqual(bad_layout.returncode, 2)
            self.assertIn("Named layouts require 32-bit records", bad_layout.stderr)

    def test_item_dbc_tool_remains_compatible(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            item = root / "Item.dbc"
            compact = [10, 1, 2, -1, 3, 4, 5, 6]
            values = tuple(value & 0xFFFFFFFF for value in compact)
            write_fixture(item, [values], 8)
            output = root / "Item_out.dbc"
            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / "item_dbc_tool.py"),
                    str(item),
                    "--ids",
                    "30",
                    "--clone",
                    "10",
                    "--output",
                    str(output),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(
                read_dbc(output).id_map()[30],
                struct.pack("<8I", 30, *values[1:]),
            )

    def test_named_layout_and_mixed_record_size(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            glyph = root / "GlyphProperties.dbc"
            write_fixture(glyph, [(9000, 90051, 1, 3113)], 4)
            listed = self.run_cli(
                "list", str(glyph), "--ids", "9000", "--layout", "GlyphProperties.dbc", "--json"
            )
            self.assertEqual(listed.returncode, 0, listed.stderr)
            fields = json.loads(listed.stdout)["records"][0]["fields"]
            self.assertEqual(fields["SpellID"], 90051)
            self.assertEqual(fields["GlyphSlotFlags"], 1)

            mixed = root / "CharBaseInfo.dbc"
            mixed.write_bytes(struct.pack("<4sIIII", b"WDBC", 1, 2, 2, 1) + b"\x02\x08\x00")
            info = self.run_cli("info", str(mixed), "--json")
            self.assertEqual(info.returncode, 0, info.stderr)
            self.assertEqual(json.loads(info.stdout)["record_size"], 2)


if __name__ == "__main__":
    unittest.main()
