from __future__ import annotations

import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(SCRIPTS / "agent"))

from lib.dbc_locales import SPELL_LOCALE_GROUPS  # noqa: E402
from lib.mpq import create_archive  # noqa: E402
from lib.sql_dump import parse_sql_file  # noqa: E402
from validate_profession_feature import (  # noqa: E402
    ProfessionValidator,
    expected_disenchant,
)

REPO_SQL = ROOT / "data" / "sql" / "custom" / "db_world" / "classic_blacksmithing_recipes.sql"


def _canonical_schema():
    parsed = parse_sql_file(REPO_SQL)
    columns: dict[str, tuple[str, ...]] = {}
    defaults: dict[str, dict[str, object]] = {}
    for insert in parsed.inserts:
        if insert.table in columns:
            continue
        columns[insert.table] = insert.columns
        sample = insert.rows[0]
        defaults[insert.table] = dict(sample)
    return columns, defaults


CANONICAL_COLUMNS, CANONICAL_DEFAULTS = _canonical_schema()


def blank_row(table: str) -> dict[str, object]:
    row: dict[str, object] = {}
    for column in CANONICAL_COLUMNS[table]:
        sample = CANONICAL_DEFAULTS[table].get(column)
        if isinstance(sample, str):
            row[column] = ""
        elif isinstance(sample, float):
            row[column] = 0.0
        else:
            row[column] = 0
    return row


def set_spell_locales(
    row: dict[str, object],
    group: str,
    *,
    en: str = "",
    es: str = "",
) -> None:
    start = SPELL_LOCALE_GROUPS[group]
    columns = CANONICAL_COLUMNS["spell_dbc"]
    row[columns[start]] = en
    row[columns[start + 6]] = es
    row[columns[start + 9]] = es


def sql_literal(value: object) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, str):
        return "'" + value.replace("\\", "\\\\").replace("'", "''") + "'"
    if isinstance(value, float):
        return repr(value)
    return str(value)


def build_sql(rows_by_table: dict[str, list[dict[str, object]]]) -> str:
    lines = ["START TRANSACTION;"]
    lines += [
        "DELETE FROM `item_template` WHERE `entry` BETWEEN 92200 AND 92200;",
        "DELETE FROM `item_template_locale` WHERE `ID` BETWEEN 92200 AND 92200 AND `locale` = 'esES';",
        "DELETE FROM `item_dbc` WHERE `ID` BETWEEN 92200 AND 92200;",
        "DELETE FROM `spell_dbc` WHERE `ID` BETWEEN 90200 AND 90200;",
        "DELETE FROM `skilllineability_dbc` WHERE `ID` BETWEEN 30200 AND 30200;",
        "DELETE FROM `trainer_spell` WHERE `TrainerId` IN (58,59,60) AND `SpellId` BETWEEN 90200 AND 90200;",
    ]
    order = [
        "item_template",
        "item_template_locale",
        "item_dbc",
        "spell_dbc",
        "skilllineability_dbc",
        "trainer_spell",
    ]
    for table in order:
        rows = rows_by_table.get(table, [])
        if not rows:
            continue
        columns = CANONICAL_COLUMNS[table]
        col_sql = ", ".join(f"`{column}`" for column in columns)
        for row in rows:
            values = ", ".join(sql_literal(row[column]) for column in columns)
            lines.append(f"INSERT INTO `{table}` ({col_sql}) VALUES ({values});")
    lines.append("COMMIT;")
    return "\n".join(lines) + "\n"


def pack_dbc_bytes(
    records: list[tuple[int, ...]],
    field_count: int,
    strings: bytes,
) -> bytes:
    payload = bytearray(b"WDBC")
    payload += struct.pack(
        "<4I", len(records), field_count, field_count * 4, len(strings)
    )
    for record in sorted(records):
        if len(record) != field_count:
            raise ValueError("record field count mismatch")
        payload += struct.pack(f"<{field_count}I", *record)
    payload += strings
    return bytes(payload)


def encode_record(
    row: dict[str, object],
    table: str,
    *,
    strings: bytearray | None = None,
    locale_groups: dict[str, int] | None = None,
) -> tuple[int, ...]:
    if strings is None:
        strings = bytearray(b"\0")
    locale_starts = list((locale_groups or {}).values())
    fields: list[int] = []
    for index, column in enumerate(CANONICAL_COLUMNS[table]):
        in_locale = any(start <= index < start + 16 for start in locale_starts)
        if in_locale:
            start = next(start for start in locale_starts if start <= index < start + 16)
            offset = index - start
            text = str(row[column] or "")
            # The SQL table duplicates esES into the schema-labeled offset 9;
            # the real client DBC slot is offset 6 only.
            if offset == 9:
                text = ""
            offset_value = 0
            if text:
                offset_value = len(strings)
                strings.extend(text.encode("utf-8") + b"\0")
            fields.append(offset_value)
        else:
            value = row[column]
            if isinstance(value, bool):
                fields.append(int(value))
            elif isinstance(value, int):
                fields.append(value & 0xFFFFFFFF)
            elif isinstance(value, float):
                fields.append(struct.unpack("<I", struct.pack("<f", value))[0])
            elif value is None:
                fields.append(0)
            else:
                raise ValueError(f"unexpected non-string value for {table}.{column}: {value!r}")
    return tuple(fields)


def build_fixture(
    root: Path,
    *,
    corrupt_sql_locale: bool = False,
    corrupt_dbc_locale: bool = False,
) -> Path:
    feature_doc = root / "docs" / "project" / "features" / "synthetic.md"
    feature_doc.parent.mkdir(parents=True, exist_ok=True)
    feature_doc.write_text("# Synthetic profession feature\n", encoding="utf-8")

    item_row = blank_row("item_template")
    item_row.update(
        {
            "entry": 92200,
            "class": 2,
            "subclass": 7,
            "SoundOverrideSubclass": -1,
            "name": "Synthetic Blade",
            "displayid": 100,
            "Quality": 2,
            "Material": 1,
            "InventoryType": 13,
            "sheath": 3,
            "ItemLevel": 10,
            "RequiredLevel": 5,
            "bonding": 2,
            "DisenchantID": 21,
            "RequiredDisenchantSkill": 1,
        }
    )
    locale_row = blank_row("item_template_locale")
    locale_row.update(
        {
            "ID": 92200,
            "locale": "esES",
            "Name": "Hoja sintética",
        }
    )
    item_dbc_row = blank_row("item_dbc")
    item_dbc_row.update(
        {
            "ID": 92200,
            "ClassID": 2,
            "SubclassID": 7,
            "Sound_Override_Subclassid": -1,
            "Material": 1,
            "DisplayInfoID": 100,
            "InventoryType": 13,
            "SheatheType": 3,
        }
    )
    spell_row = blank_row("spell_dbc")
    spell_row.update(
        {
            "ID": 90200,
            "Effect_1": 24,
            "EffectItemType_1": 92200,
            "Reagent_1": 2840,
            "ReagentCount_1": 4,
        }
    )
    set_spell_locales(spell_row, "Name", en="Synthetic Blade", es="Hoja sintética")
    if corrupt_sql_locale:
        # Simulates the original bug: Spanish only in schema-labeled esES
        # offset 9, leaving the real client esES offset 6 empty.
        spell_row[CANONICAL_COLUMNS["spell_dbc"][142]] = ""
    sla_row = blank_row("skilllineability_dbc")
    sla_row.update(
        {
            "ID": 30200,
            "SkillLine": 164,
            "Spell": 90200,
            "MinSkillLineRank": 1,
            "TrivialSkillLineRankHigh": 41,
            "TrivialSkillLineRankLow": 21,
        }
    )
    trainer_rows = []
    for trainer_id in (58, 59, 60):
        row = blank_row("trainer_spell")
        row.update(
            {
                "TrainerId": trainer_id,
                "SpellId": 90200,
                "MoneyCost": 50,
                "ReqSkillLine": 164,
                "ReqSkillRank": 1,
            }
        )
        trainer_rows.append(row)

    rows_by_table = {
        "item_template": [item_row],
        "item_template_locale": [locale_row],
        "item_dbc": [item_dbc_row],
        "spell_dbc": [spell_row],
        "skilllineability_dbc": [sla_row],
        "trainer_spell": trainer_rows,
    }
    sql_path = root / "data" / "sql" / "custom" / "db_world" / "synthetic.sql"
    sql_path.parent.mkdir(parents=True, exist_ok=True)
    sql_path.write_text(build_sql(rows_by_table), encoding="utf-8")
    (sql_path.parent / "manifest.txt").write_text(
        "synthetic.sql\n", encoding="utf-8"
    )

    dbc_root = root / "dbc"
    dbc_root.mkdir(parents=True, exist_ok=True)
    item_bytes = pack_dbc_bytes(
        [encode_record(item_dbc_row, "item_dbc")], 8, b"\0"
    )
    (dbc_root / "Item.dbc").write_bytes(item_bytes)
    sla_strings = bytearray(b"\0")
    sla_bytes = pack_dbc_bytes(
        [encode_record(sla_row, "skilllineability_dbc", strings=sla_strings)],
        14,
        bytes(sla_strings),
    )
    (dbc_root / "SkillLineAbility.dbc").write_bytes(sla_bytes)
    spell_strings = bytearray(b"\0")
    spell_fields = list(
        encode_record(
            spell_row,
            "spell_dbc",
            strings=spell_strings,
            locale_groups=SPELL_LOCALE_GROUPS,
        )
    )
    if corrupt_dbc_locale:
        # Simulates Spanish written to the wrong client slot (offset 9).
        spell_fields[145] = spell_fields[142]
        spell_fields[142] = 0
    spell_bytes = pack_dbc_bytes(
        [tuple(spell_fields)], 234, bytes(spell_strings)
    )
    (dbc_root / "Spell.dbc").write_bytes(spell_bytes)

    for relative in (
        "client_patches/root1/patch-Z.mpq",
        "client_patches/root2/patch-Z.mpq",
    ):
        create_archive(
            root / relative,
            {
                "DBFilesClient\\Item.dbc": item_bytes,
                "DBFilesClient\\SkillLineAbility.dbc": sla_bytes,
            },
        )
    for relative in (
        "client_patches/patch-enUS-Z.mpq",
        "client_patches/patch-esES-Z.mpq",
    ):
        create_archive(
            root / relative,
            {"DBFilesClient\\Spell.dbc": spell_bytes},
        )

    spec = {
        "feature": "Synthetic profession feature",
        "feature_doc": "docs/project/features/synthetic.md",
        "skill_line_id": 164,
        "trainer_ids": [58, 59, 60],
        "ranges": {
            "item_template": [92200, 92200],
            "item_template_locale": [92200, 92200],
            "item_dbc": [92200, 92200],
            "spell_dbc": [90200, 90200],
            "skilllineability_dbc": [30200, 30200],
        },
        "recipe_spell_range": [90200, 90200],
        "recipe_effect": 24,
        "check_disenchant_tiers": True,
        "sql": {"new_content": "data/sql/custom/db_world/synthetic.sql"},
        "manifest": "data/sql/custom/db_world/manifest.txt",
        "dbc_dir": "dbc",
        "client_patches": {
            "root": [
                "client_patches/root1/patch-Z.mpq",
                "client_patches/root2/patch-Z.mpq",
            ],
            "locale": [
                "client_patches/patch-enUS-Z.mpq",
                "client_patches/patch-esES-Z.mpq",
            ],
        },
        "expected_counts": {
            "item_template": 1,
            "item_template_locale": 1,
            "item_dbc": 1,
            "spell_dbc": 1,
            "skilllineability_dbc": 1,
            "trainer_spell": 3,
        },
    }
    spec_path = root / "spec.json"
    spec_path.write_text(json.dumps(spec, indent=2), encoding="utf-8")
    return spec_path


class ProfessionValidatorTests(unittest.TestCase):
    def test_expected_disenchant_tiers(self) -> None:
        self.assertEqual(expected_disenchant(2, 10, 2, 7), (21, 1))
        self.assertEqual(expected_disenchant(2, 10, 4, 1), (1, 1))
        self.assertEqual(expected_disenchant(3, 30, 2, 7), (42, 50))
        self.assertEqual(expected_disenchant(4, 66, 4, 0), (65, 225))
        self.assertEqual(expected_disenchant(4, 80, 4, 2), (65, 225))
        self.assertEqual(expected_disenchant(4, 60, 4, 0), (0, -1))
        self.assertEqual(expected_disenchant(4, 90, 4, 2), (0, -1))
        self.assertEqual(expected_disenchant(2, 20, 0, 6), (0, -1))
        self.assertEqual(expected_disenchant(1, 10, 2, 7), (0, -1))

    def test_valid_synthetic_fixture_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            spec_path = build_fixture(root)
            validator = ProfessionValidator(root, spec_path)
            validator.run()
            self.assertEqual(validator.failures, [])
            self.assertEqual(validator.summary["new_items"], 1)
            self.assertEqual(validator.summary["trainer_rows"], 3)

    def test_catches_sql_locale_written_only_to_wrong_slot(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            spec_path = build_fixture(root, corrupt_sql_locale=True)
            validator = ProfessionValidator(root, spec_path)
            validator.run()
            self.assertTrue(validator.failures)
            self.assertTrue(
                any("spell_dbc ID 90200" in failure and "esES" in failure for failure in validator.failures),
                validator.failures,
            )

    def test_catches_dbc_locale_written_only_to_wrong_slot(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            spec_path = build_fixture(root, corrupt_dbc_locale=True)
            validator = ProfessionValidator(root, spec_path)
            validator.run()
            self.assertTrue(validator.failures)
            self.assertTrue(
                any("unexpected locale slot" in failure or "field 142" in failure for failure in validator.failures),
                validator.failures,
            )

    def test_repository_blacksmithing_spec_passes(self) -> None:
        spec_path = ROOT / "scripts" / "agent" / "profession_specs" / "classic-blacksmithing-1-300.json"
        validator = ProfessionValidator(ROOT, spec_path)
        validator.run()
        self.assertEqual(validator.failures, [])
        self.assertEqual(validator.summary["new_items"], 166)
        self.assertEqual(validator.summary["new_spells"], 151)
        self.assertEqual(validator.summary["recipe_spells"], 138)
        self.assertEqual(validator.summary["skilllineability_rows"], 138)
        self.assertEqual(validator.summary["trainer_rows"], 173)
        self.assertEqual(validator.summary["existing_item_updates"], 76)
        self.assertEqual(validator.summary["existing_spell_updates"], 98)

    def test_repository_jewelry_spec_passes(self) -> None:
        spec_path = ROOT / "scripts" / "agent" / "profession_specs" / "classic-jewelry-1-300.json"
        validator = ProfessionValidator(ROOT, spec_path)
        validator.run()
        self.assertEqual(validator.failures, [])
        self.assertEqual(validator.summary["new_items"], 101)
        self.assertEqual(validator.summary["new_spells"], 77)
        self.assertEqual(validator.summary["trainer_rows"], 86)
        self.assertEqual(validator.summary["existing_item_updates"], 28)
        self.assertEqual(validator.summary["existing_spell_updates"], 38)

    def test_catches_trivial_skill_above_classic_cap(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            spec_path = build_fixture(root)
            spec = json.loads(spec_path.read_text(encoding="utf-8"))
            spec["classic_skill_cap"] = 20
            spec_path.write_text(json.dumps(spec, indent=2), encoding="utf-8")
            validator = ProfessionValidator(root, spec_path)
            validator.run()
            self.assertTrue(
                any("exceeds classic skill cap" in failure for failure in validator.failures),
                validator.failures,
            )

    def test_catches_classic_skill_threshold_curve_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            spec_path = build_fixture(root)
            spec = json.loads(spec_path.read_text(encoding="utf-8"))
            spec["classic_skill_cap"] = 300
            spec["classic_skill_thresholds"] = [10, 30]
            spec_path.write_text(json.dumps(spec, indent=2), encoding="utf-8")
            validator = ProfessionValidator(root, spec_path)
            validator.run()
            self.assertTrue(
                any(
                    "expected thresholds Low=11/High=31" in failure
                    for failure in validator.failures
                ),
                validator.failures,
            )

    def test_repository_leatherworking_spec_passes(self) -> None:
        spec_path = ROOT / "scripts" / "agent" / "profession_specs" / "classic-leatherworking-1-300.json"
        validator = ProfessionValidator(ROOT, spec_path)
        validator.run()
        self.assertEqual(validator.failures, [])
        self.assertEqual(validator.summary["new_items"], 116)
        self.assertEqual(validator.summary["new_spells"], 93)
        self.assertEqual(validator.summary["trainer_rows"], 74)
        self.assertEqual(validator.summary["recipe_spells"], 83)
        self.assertEqual(validator.summary["skilllineability_rows"], 83)
        self.assertEqual(validator.summary["enchantment_rows"], 8)
        self.assertEqual(validator.summary["existing_item_updates"], 80)
        self.assertEqual(validator.summary["existing_spell_updates"], 37)

    def test_repository_tailoring_spec_passes(self) -> None:
        spec_path = ROOT / "scripts" / "agent" / "profession_specs" / "classic-tailoring-1-300.json"
        validator = ProfessionValidator(ROOT, spec_path)
        validator.run()
        self.assertEqual(validator.failures, [])
        self.assertEqual(validator.summary["new_items"], 111)
        self.assertEqual(validator.summary["new_spells"], 86)
        self.assertEqual(validator.summary["trainer_rows"], 63)
        self.assertEqual(validator.summary["recipe_spells"], 75)
        self.assertEqual(validator.summary["skilllineability_rows"], 75)
        self.assertEqual(validator.summary["enchantment_rows"], 9)
        self.assertEqual(validator.summary["existing_item_updates"], 67)
        self.assertEqual(validator.summary["existing_spell_updates"], 33)

    def test_repository_alchemy_spec_passes(self) -> None:
        spec_path = ROOT / "scripts" / "agent" / "profession_specs" / "classic-alchemy-1-300.json"
        validator = ProfessionValidator(ROOT, spec_path)
        validator.run()
        self.assertEqual(validator.failures, [])
        self.assertEqual(validator.summary["new_items"], 81)
        self.assertEqual(validator.summary["new_spells"], 137)
        self.assertEqual(validator.summary["recipe_spells"], 59)
        self.assertEqual(validator.summary["skilllineability_rows"], 59)
        self.assertEqual(validator.summary["trainer_rows"], 60)
        self.assertEqual(validator.summary["existing_item_updates"], 19)
        self.assertEqual(validator.summary["existing_spell_updates"], 33)

    def test_repository_engineering_spec_passes(self) -> None:
        spec_path = ROOT / "scripts" / "agent" / "profession_specs" / "classic-engineering-1-300.json"
        validator = ProfessionValidator(ROOT, spec_path)
        validator.run()
        self.assertEqual(validator.failures, [])
        self.assertEqual(validator.summary["new_items"], 80)
        self.assertEqual(validator.summary["new_spells"], 85)
        self.assertEqual(validator.summary["recipe_spells"], 58)
        self.assertEqual(validator.summary["skilllineability_rows"], 58)
        self.assertEqual(validator.summary["enchantment_rows"], 2)
        self.assertEqual(validator.summary["trainer_rows"], 60)
        self.assertEqual(validator.summary["existing_item_updates"], 2)
        self.assertEqual(validator.summary["existing_spell_updates"], 29)

    def test_repository_enchanting_spec_passes(self) -> None:
        spec_path = ROOT / "scripts" / "agent" / "profession_specs" / "classic-enchanting-1-300.json"
        validator = ProfessionValidator(ROOT, spec_path)
        validator.run()
        self.assertEqual(validator.failures, [])
        self.assertEqual(validator.summary["new_items"], 83)
        self.assertEqual(validator.summary["new_spells"], 55)
        self.assertEqual(validator.summary["recipe_spells"], 50)
        self.assertEqual(validator.summary["skilllineability_rows"], 50)
        self.assertEqual(validator.summary["enchantment_rows"], 64)
        self.assertEqual(validator.summary["trainer_rows"], 49)
        self.assertEqual(validator.summary["existing_item_updates"], 0)
        self.assertEqual(validator.summary["existing_spell_updates"], 40)

    def test_catches_enchanting_clone_and_recipe_effect_mismatches(self) -> None:
        source = ROOT / "scripts" / "agent" / "profession_specs" / "classic-enchanting-1-300.json"
        spec = json.loads(source.read_text(encoding="utf-8"))
        first_recipe = next(iter(spec["enchanting_recipes"]))
        # N01 is +1 Intellect; ask the validator to expect +2 instead.
        spec["enchanting_recipes"][first_recipe]["effects"][0][2] = 2
        spec["existing_enchantment_clones"]["7771"]["base_level"] = 56
        with tempfile.TemporaryDirectory() as tmp:
            spec_path = Path(tmp) / "enchanting.json"
            spec_path.write_text(json.dumps(spec), encoding="utf-8")
            validator = ProfessionValidator(ROOT, spec_path)
            validator.run()
        self.assertTrue(
            any(
                "spellitemenchantment 4300 EffectPointsMin_1=1, expected 2" in failure
                for failure in validator.failures
            ),
            validator.failures,
        )
        self.assertTrue(
            any(
                "existing clone spell 7771: tracked Spell.dbc BaseLevel=12, expected 56"
                in failure
                for failure in validator.failures
            ),
            validator.failures,
        )

    def test_catches_engineering_trainer_ability_mismatch(self) -> None:
        source = ROOT / "scripts" / "agent" / "profession_specs" / "classic-engineering-1-300.json"
        spec = json.loads(source.read_text(encoding="utf-8"))
        spec["trainer_required_abilities"]["103"] = 20219
        with tempfile.TemporaryDirectory() as tmp:
            spec_path = Path(tmp) / "engineering.json"
            spec_path.write_text(json.dumps(spec), encoding="utf-8")
            validator = ProfessionValidator(ROOT, spec_path)
            validator.run()
        self.assertTrue(
            any(
                "trainer_spell (103, 91020): ReqAbility1=20222, expected 20219" in failure
                for failure in validator.failures
            ),
            validator.failures,
        )

    def test_catches_engineering_scope_and_forbidden_drop_condition_config(self) -> None:
        source = ROOT / "scripts" / "agent" / "profession_specs" / "classic-engineering-1-300.json"
        spec = json.loads(source.read_text(encoding="utf-8"))
        first_scope = next(iter(spec["scope_enchantments"].values()))
        first_scope["value"] = 999
        first_drop = next(iter(spec["recipe_drops"].values()))
        first_drop["required_skill"] = [202, 299]
        with tempfile.TemporaryDirectory() as tmp:
            spec_path = Path(tmp) / "engineering.json"
            spec_path.write_text(json.dumps(spec), encoding="utf-8")
            validator = ProfessionValidator(ROOT, spec_path)
            validator.run()
        self.assertTrue(
            any("scope spellitemenchantment 4200" in failure for failure in validator.failures),
            validator.failures,
        )
        self.assertTrue(
            any(
                "required_skill is not allowed" in failure
                for failure in validator.failures
            ),
            validator.failures,
        )

    def test_catches_recipe_drop_chance_outside_30_50_band(self) -> None:
        source = ROOT / "scripts" / "agent" / "profession_specs" / "classic-jewelry-1-300.json"
        spec = json.loads(source.read_text(encoding="utf-8"))
        first_drop = next(iter(spec["recipe_drops"].values()))
        first_drop["chance"] = 20
        with tempfile.TemporaryDirectory() as tmp:
            spec_path = Path(tmp) / "jewelry.json"
            spec_path.write_text(json.dumps(spec), encoding="utf-8")
            validator = ProfessionValidator(ROOT, spec_path)
            validator.run()
        self.assertTrue(
            any(
                "outside the project 30-50% boss recipe drop band" in failure
                for failure in validator.failures
            ),
            validator.failures,
        )

    def test_catches_engineering_scope_without_enchantment_range(self) -> None:
        source = ROOT / "scripts" / "agent" / "profession_specs" / "classic-engineering-1-300.json"
        spec = json.loads(source.read_text(encoding="utf-8"))
        spec["ranges"].pop("spellitemenchantment_dbc")
        with tempfile.TemporaryDirectory() as tmp:
            spec_path = Path(tmp) / "engineering.json"
            spec_path.write_text(json.dumps(spec), encoding="utf-8")
            validator = ProfessionValidator(ROOT, spec_path)
            validator.run()
        self.assertTrue(
            any(
                "scope_enchantments requires a spellitemenchantment_dbc range" in failure
                for failure in validator.failures
            ),
            validator.failures,
        )

    def test_catches_trainer_update_outside_configured_templates(self) -> None:
        source = ROOT / "scripts" / "agent" / "profession_specs" / "classic-alchemy-1-300.json"
        spec = json.loads(source.read_text(encoding="utf-8"))
        rebalance = (ROOT / spec["existing_updates"]["sql"]).read_text(encoding="utf-8")
        bad_rebalance = rebalance.replace(
            "WHERE `SpellId` = 3450 AND `TrainerId` IN (611,612,613);",
            "WHERE `SpellId` = 3450 AND `TrainerId` IN (611,612,999);",
        )
        self.assertNotEqual(bad_rebalance, rebalance)
        with tempfile.TemporaryDirectory() as tmp:
            bad_sql = Path(tmp) / "classic_alchemy_rebalance.sql"
            bad_sql.write_text(bad_rebalance, encoding="utf-8")
            spec["existing_updates"]["sql"] = str(bad_sql)
            spec_path = Path(tmp) / "alchemy.json"
            spec_path.write_text(json.dumps(spec), encoding="utf-8")
            validator = ProfessionValidator(ROOT, spec_path)
            validator.run()
        self.assertTrue(
            any(
                "trainer_spell UPDATE TrainerId set" in failure
                for failure in validator.failures
            ),
            validator.failures,
        )

    def test_catches_trainer_update_with_extra_or_predicate(self) -> None:
        source = ROOT / "scripts" / "agent" / "profession_specs" / "classic-alchemy-1-300.json"
        spec = json.loads(source.read_text(encoding="utf-8"))
        rebalance = (ROOT / spec["existing_updates"]["sql"]).read_text(encoding="utf-8")
        bad_rebalance = rebalance.replace(
            "WHERE `SpellId` = 3450 AND `TrainerId` IN (611,612,613);",
            "WHERE `SpellId` = 3450 AND (`TrainerId` IN (611,612,613) OR 1 = 1);",
        )
        self.assertNotEqual(bad_rebalance, rebalance)
        with tempfile.TemporaryDirectory() as tmp:
            bad_sql = Path(tmp) / "classic_alchemy_rebalance.sql"
            bad_sql.write_text(bad_rebalance, encoding="utf-8")
            spec["existing_updates"]["sql"] = str(bad_sql)
            spec_path = Path(tmp) / "alchemy.json"
            spec_path.write_text(json.dumps(spec), encoding="utf-8")
            validator = ProfessionValidator(ROOT, spec_path)
            validator.run()
        self.assertTrue(
            any(
                "trainer_spell UPDATE must match" in failure
                for failure in validator.failures
            ),
            validator.failures,
        )

    def test_catches_tailoring_container_and_spellthread_contract_mismatches(self) -> None:
        source = ROOT / "scripts" / "agent" / "profession_specs" / "classic-tailoring-1-300.json"
        spec = json.loads(source.read_text(encoding="utf-8"))
        spec["container_items"]["92642"]["slots"] = 99
        spec["permanent_enhancements"]["92651"]["native_base_level"] = 14
        with tempfile.TemporaryDirectory() as tmp:
            spec_path = Path(tmp) / "tailoring.json"
            spec_path.write_text(json.dumps(spec), encoding="utf-8")
            validator = ProfessionValidator(ROOT, spec_path)
            validator.run()
        self.assertTrue(
            any("container item 92642" in failure and "ContainerSlots" in failure for failure in validator.failures),
            validator.failures,
        )
        self.assertTrue(
            any("BaseLevel" in failure and "92651" in failure for failure in validator.failures),
            validator.failures,
        )

    def test_catches_trainer_recipe_set_missing_row(self) -> None:
        source = ROOT / "scripts" / "agent" / "profession_specs" / "classic-tailoring-1-300.json"
        spec = json.loads(source.read_text(encoding="utf-8"))
        spec["trainer_recipe_sets"]["636"] = [[90601, 90604]]
        with tempfile.TemporaryDirectory() as tmp:
            spec_path = Path(tmp) / "tailoring.json"
            spec_path.write_text(json.dumps(spec), encoding="utf-8")
            validator = ProfessionValidator(ROOT, spec_path)
            validator.run()
        self.assertTrue(
            any(
                "trainer_spell has 1 unexpected row" in failure
                and "(636, 90600)" in failure
                for failure in validator.failures
            ),
            validator.failures,
        )


    def test_catches_mastery_contract_mismatches(self) -> None:
        source = ROOT / "scripts" / "agent" / "profession_specs" / "classic-blacksmithing-1-300.json"
        spec = json.loads(source.read_text(encoding="utf-8"))
        spec["mastery"]["tiers"]["t1"]["alternatives"][0]["display_id"] = 18751
        spec["mastery"]["tiers"]["t2"]["level"] = 46
        spec["mastery"]["master"]["name_en"] = "Wrong Name"
        with tempfile.TemporaryDirectory() as tmp:
            spec_path = Path(tmp) / "blacksmithing.json"
            spec_path.write_text(json.dumps(spec), encoding="utf-8")
            validator = ProfessionValidator(ROOT, spec_path)
            validator.run()
        self.assertTrue(
            any(
                "mastery crafted item 93144: displayid=27202, expected 18751" in failure
                for failure in validator.failures
            ),
            validator.failures,
        )
        self.assertTrue(
            any("mastery quest 91102: MinLevel=45, expected 46" in failure for failure in validator.failures),
            validator.failures,
        )
        self.assertTrue(
            any("mastery master NPC 90500: name=" in failure for failure in validator.failures),
            validator.failures,
        )

    def test_catches_mastery_missing_pattern_reward(self) -> None:
        source = ROOT / "scripts" / "agent" / "profession_specs" / "classic-blacksmithing-1-300.json"
        spec = json.loads(source.read_text(encoding="utf-8"))
        spec["mastery"]["tiers"]["t1"]["alternatives"].pop()
        with tempfile.TemporaryDirectory() as tmp:
            spec_path = Path(tmp) / "blacksmithing.json"
            spec_path.write_text(json.dumps(spec), encoding="utf-8")
            validator = ProfessionValidator(ROOT, spec_path)
            validator.run()
        self.assertTrue(
            any(
                "mastery quest 91101: reward patterns" in failure
                and "93147" in failure
                for failure in validator.failures
            ),
            validator.failures,
        )


    def test_catches_mastery_native_mechanics_and_npcflag_gaps(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            # Trainer npcflag must be 83 (gossip + questgiver + trainer + profession trainer).
            source = ROOT / "scripts" / "agent" / "profession_specs" / "classic-blacksmithing-1-300.json"
            spec = json.loads(source.read_text(encoding="utf-8"))
            rebalance = (ROOT / spec["existing_updates"]["sql"]).read_text(encoding="utf-8")
            bad_rebalance = rebalance.replace(
                "UPDATE `creature_template` SET `npcflag` = 83 WHERE `entry` = 10266;",
                "UPDATE `creature_template` SET `npcflag` = 3 WHERE `entry` = 10266;",
            )
            self.assertNotEqual(bad_rebalance, rebalance)
            bad_sql = tmp_path / "classic_blacksmithing_rebalance.sql"
            bad_sql.write_text(bad_rebalance, encoding="utf-8")
            spec["existing_updates"]["sql"] = str(bad_sql)
            spec_path = tmp_path / "blacksmithing.json"
            spec_path.write_text(json.dumps(spec), encoding="utf-8")
            validator = ProfessionValidator(ROOT, spec_path)
            validator.run()
            self.assertTrue(
                any(
                    "mastery breadcrumb trainer 10266: npcflag update value 3, expected 83" in failure
                    for failure in validator.failures
                ),
                validator.failures,
            )

            # Leatherworking absorb proc must use the native "when struck" proc mask.
            source = ROOT / "scripts" / "agent" / "profession_specs" / "classic-leatherworking-1-300.json"
            spec = json.loads(source.read_text(encoding="utf-8"))
            spec["mastery"]["proc_items"]["t2"]["proc_type_mask"] = 40
            spec_path = tmp_path / "leatherworking.json"
            spec_path.write_text(json.dumps(spec), encoding="utf-8")
            validator = ProfessionValidator(ROOT, spec_path)
            validator.run()
            self.assertTrue(
                any(
                    "mastery proc aura 91206: ProcTypeMask=139944, expected 40" in failure
                    for failure in validator.failures
                ),
                validator.failures,
            )

            # Enchanting mastery use spells must target any weapon subclass (mask 0).
            source = ROOT / "scripts" / "agent" / "profession_specs" / "classic-enchanting-1-300.json"
            spec = json.loads(source.read_text(encoding="utf-8"))
            spec["mastery"]["enchantments"]["t1"]["equipped_item_subclass"] = 189939
            spec_path = tmp_path / "enchanting.json"
            spec_path.write_text(json.dumps(spec), encoding="utf-8")
            validator = ProfessionValidator(ROOT, spec_path)
            validator.run()
            self.assertTrue(
                any(
                    "mastery enchantment use spell 91225: EquippedItemSubclass=0, expected 189939" in failure
                    for failure in validator.failures
                ),
                validator.failures,
            )


if __name__ == "__main__":
    unittest.main()
