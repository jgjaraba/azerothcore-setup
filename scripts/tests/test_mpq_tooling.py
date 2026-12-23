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

from lib import mpq as mpq_lib  # noqa: E402
from lib.mpq import (  # noqa: E402
    EMPTY_HASH,
    MPQArchive,
    MPQError,
    MPQHashEntry,
    create_archive,
    normalize_name,
    update_archive,
)


class MpqLibraryTests(unittest.TestCase):
    def test_roundtrip_empty_small_and_large_members(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.mpq"
            files = {
                "DBFilesClient/Empty.dbc": b"",
                "DBFilesClient/Small.dbc": b"hello world",
                "Interface/Large.blp": bytes((i * 37 + 11) % 256 for i in range(12000)),
            }
            create_archive(path, files)
            archive = MPQArchive(path)
            self.assertEqual(archive.validate(), [])
            for name, expected in files.items():
                self.assertEqual(archive.read_file(name), expected)
                found = archive.lookup(normalize_name(name))
                self.assertIsNotNone(found)
                slot, entry = found
                self.assertGreaterEqual(slot, 0)
                self.assertLess(entry.block_table_index, len(archive.block_table))
            listfile = archive.read_file("(listfile)")
            self.assertIn(b"DBFilesClient\\Small.dbc", listfile)

    def test_update_preserves_unchanged_raw_blocks_and_hash_slots(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source.mpq"
            output = root / "output.mpq"
            create_archive(
                source,
                {
                    "DBFilesClient/Item.dbc": b"item-old" * 10,
                    "Interface/Large.blp": bytes((i * 13) % 251 for i in range(9000)),
                    "Text/Keep.txt": b"keep me intact",
                },
            )
            old = MPQArchive(source)
            old_slots = {
                name: old.lookup(name)[0] for name in old.names
            }
            old_blocks = {
                name: old.block_for(name) for name in old.names
            }

            report = update_archive(
                source,
                output,
                replacements={"DBFilesClient/Item.dbc": b"item-new"},
                additions={"DBFilesClient/SpellItemEnchantment.dbc": b"ench" * 500},
            )
            self.assertEqual(report.replaced, ("DBFilesClient\\Item.dbc",))
            self.assertEqual(
                report.added, ("DBFilesClient\\SpellItemEnchantment.dbc",)
            )
            self.assertEqual(report.block_count, 5)

            new = MPQArchive(output)
            self.assertEqual(new.validate(), [])
            self.assertEqual(new.read_file("DBFilesClient/Item.dbc"), b"item-new")
            self.assertEqual(
                new.read_file("DBFilesClient/SpellItemEnchantment.dbc"), b"ench" * 500
            )
            self.assertEqual(
                new.read_file("Interface/Large.blp"),
                bytes((i * 13) % 251 for i in range(9000)),
            )
            self.assertEqual(
                new.read_file("Text/Keep.txt"), b"keep me intact"
            )
            for name in old.names:
                # Same hash-table size, so preserved names keep their slot.
                self.assertEqual(new.lookup(name)[0], old_slots[name], name)
                if name == "DBFilesClient\\Item.dbc":
                    continue
                old_block = old_blocks[name]
                new_block = new.block_for(name)
                old_raw = old.raw[old_block.offset : old_block.offset + old_block.archived_size]
                new_raw = new.raw[new_block.offset : new_block.offset + new_block.archived_size]
                self.assertEqual(old_raw, new_raw, name)
                self.assertEqual(old_block.size, new_block.size, name)
                self.assertEqual(old_block.flags, new_block.flags, name)

    def test_validate_detects_hash_a_bug_and_update_recovers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            good = root / "good.mpq"
            files = {
                f"DBFilesClient/File{i:02d}.dbc": f"payload-{i}".encode()
                for i in range(20)
            }
            create_archive(good, files)
            archive = MPQArchive(good)
            self.assertEqual(archive.validate(), [])

            size = archive.header.hash_table_entries
            target = None
            target_slot = None
            wrong_slot = None
            for name in archive.names:
                correct_slot, _ = archive.lookup(name)
                candidate = mpq_lib.mpq_hash(name, mpq_lib.HASH_A) % size
                if candidate != correct_slot and archive.hash_table[candidate].is_empty:
                    target = name
                    target_slot = correct_slot
                    wrong_slot = candidate
                    break
            self.assertIsNotNone(target)
            assert target is not None
            assert target_slot is not None
            assert wrong_slot is not None
            # Guard the premise: HASH_A placement differs from the working slot.
            self.assertNotEqual(target_slot, wrong_slot)
            self.assertEqual(
                mpq_lib.mpq_hash(target, mpq_lib.HASH_A) % size, wrong_slot
            )

            entries = list(archive.hash_table)
            entries[wrong_slot] = entries[target_slot]
            entries[target_slot] = MPQHashEntry(*EMPTY_HASH)
            hash_raw = b"".join(
                struct.pack(
                    "<2I2HI",
                    entry.hash_a,
                    entry.hash_b,
                    entry.locale,
                    entry.platform,
                    entry.block_table_index,
                )
                for entry in entries
            )
            encrypted = mpq_lib.encrypt_table(
                hash_raw, mpq_lib.mpq_hash("(hash table)", mpq_lib.HASH_TABLE)
            )
            raw = bytearray(good.read_bytes())
            start = archive.header.hash_table_offset
            raw[start : start + len(encrypted)] = encrypted
            broken_path = root / "broken.mpq"
            broken_path.write_bytes(bytes(raw))

            broken = MPQArchive(broken_path)
            self.assertIsNone(broken.lookup(target))
            errors = broken.validate()
            self.assertTrue(
                any(
                    "client hash lookup failed" in error and repr(target) in error
                    for error in errors
                ),
                errors,
            )
            self.assertTrue(any("not reachable" in error for error in errors), errors)

            fixed_path = root / "fixed.mpq"
            update_archive(
                broken_path,
                fixed_path,
                replacements={target: b"replacement"},
            )
            fixed = MPQArchive(fixed_path)
            self.assertEqual(fixed.validate(), [])
            self.assertEqual(fixed.read_file(target), b"replacement")

    def test_update_rejects_unknown_or_duplicate_members(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source.mpq"
            create_archive(source, {"A.txt": b"a"})
            with self.assertRaises(MPQError):
                update_archive(
                    source,
                    root / "out.mpq",
                    replacements={"Missing.txt": b"x"},
                )
            with self.assertRaises(MPQError):
                update_archive(
                    source,
                    root / "out.mpq",
                    additions={"A.txt": b"x"},
                )


class MpqToolCliTests(unittest.TestCase):
    def run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPTS / "mpq_tool.py"), *args],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_info_list_validate_extract_update_compare(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source.mpq"
            create_archive(
                source,
                {
                    "DBFilesClient/Item.dbc": b"old-item",
                    "Interface/Keep.txt": b"same",
                },
            )
            info = self.run_cli("info", str(source), "--json")
            self.assertEqual(info.returncode, 0, info.stderr)
            info_payload = json.loads(info.stdout)
            self.assertEqual(info_payload["members_listed"], 2)
            self.assertEqual(info_payload["validation_errors"], [])

            listed = self.run_cli("list", str(source), "--json")
            self.assertEqual(listed.returncode, 0, listed.stderr)
            names = [m["name"] for m in json.loads(listed.stdout)["members"]]
            self.assertEqual(names, ["DBFilesClient\\Item.dbc", "Interface\\Keep.txt"])

            validated = self.run_cli(
                "validate",
                str(source),
                "--expect-member",
                "DBFilesClient/Item.dbc",
                "--json",
            )
            self.assertEqual(validated.returncode, 0, validated.stderr)
            self.assertTrue(json.loads(validated.stdout)["valid"])

            missing = self.run_cli(
                "validate", str(source), "--expect-member", "Missing.dbc", "--json"
            )
            self.assertEqual(missing.returncode, 1)
            self.assertFalse(json.loads(missing.stdout)["valid"])

            extracted = root / "extracted.dbc"
            extract = self.run_cli(
                "extract",
                str(source),
                "DBFilesClient/Item.dbc",
                "--output",
                str(extracted),
            )
            self.assertEqual(extract.returncode, 0, extract.stderr)
            self.assertEqual(extracted.read_bytes(), b"old-item")

            replacement = root / "Item.dbc"
            replacement.write_bytes(b"new-item")
            addition = root / "SpellItemEnchantment.dbc"
            addition.write_bytes(b"ench")
            output = root / "output.mpq"
            updated = self.run_cli(
                "update",
                str(source),
                str(output),
                "--replace",
                f"DBFilesClient/Item.dbc={replacement}",
                "--add",
                f"DBFilesClient/SpellItemEnchantment.dbc={addition}",
                "--json",
            )
            self.assertEqual(updated.returncode, 0, updated.stderr)
            payload = json.loads(updated.stdout)
            self.assertEqual(payload["validation_errors"], [])
            self.assertEqual(payload["added"], ["DBFilesClient\\SpellItemEnchantment.dbc"])

            compared = self.run_cli(
                "compare", str(source), str(output), "--fail-on-diff", "--json"
            )
            self.assertEqual(compared.returncode, 1)
            diff = json.loads(compared.stdout)
            self.assertEqual(
                diff["added_in_right"], ["DBFilesClient\\SpellItemEnchantment.dbc"]
            )
            self.assertEqual(diff["changed_members"], ["DBFilesClient\\Item.dbc"])

            identical = self.run_cli(
                "compare",
                str(output),
                str(output),
                "--byte-identical",
                "--fail-on-diff",
                "--json",
            )
            self.assertEqual(identical.returncode, 0, identical.stderr)
            self.assertTrue(json.loads(identical.stdout)["identical"])

            bad_update = self.run_cli(
                "update", str(source), str(root / "x.mpq"), "--replace", "bad"
            )
            self.assertEqual(bad_update.returncode, 2)
            self.assertIn("ERROR:", bad_update.stderr)


if __name__ == "__main__":
    unittest.main()
