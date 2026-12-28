from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

from lib.dbc_locales import (  # noqa: E402
    DBC_LOCALE_SLOTS,
    ENCHANT_NAME_ENUS,
    ENCHANT_NAME_ESES,
    ITEM_LIMIT_CATEGORY_LOCALE_GROUPS,
    SPELL_AURA_DESCRIPTION_ESES,
    SPELL_AURA_DESCRIPTION_ENUS,
    SPELL_DESCRIPTION_ENUS,
    SPELL_DESCRIPTION_ESES,
    SPELL_ITEM_ENCHANTMENT_LOCALE_GROUPS,
    SPELL_LOCALE_GROUPS,
    SPELL_NAME_ENUS,
    SPELL_NAME_ESES,
    SQL_LOCALE_LABEL_SLOTS,
    dbc_locale_field,
    find_nonempty_locales,
    get_localized_string,
    read_dbc_string,
    sql_locale_field,
)
from lib.mpq import MPQArchive  # noqa: E402
from lib.wdbc import read_dbc, unpack_record  # noqa: E402


class DbcLocaleHelpersTests(unittest.TestCase):
    def test_verified_335_locale_slots(self) -> None:
        self.assertEqual(DBC_LOCALE_SLOTS["enUS"], 0)
        self.assertEqual(DBC_LOCALE_SLOTS["esES"], 6)
        self.assertEqual(SQL_LOCALE_LABEL_SLOTS["esES"], 9)
        self.assertEqual(SPELL_NAME_ENUS, 136)
        self.assertEqual(SPELL_NAME_ESES, 142)
        self.assertEqual(SPELL_DESCRIPTION_ENUS, 170)
        self.assertEqual(SPELL_DESCRIPTION_ESES, 176)
        self.assertEqual(SPELL_AURA_DESCRIPTION_ENUS, 187)
        self.assertEqual(SPELL_AURA_DESCRIPTION_ESES, 193)
        self.assertEqual(ENCHANT_NAME_ENUS, 14)
        self.assertEqual(ENCHANT_NAME_ESES, 20)
        self.assertEqual(dbc_locale_field(136, "esES"), 142)
        self.assertEqual(sql_locale_field(136, "esES"), 145)
        self.assertEqual(SPELL_LOCALE_GROUPS["Description"], 170)
        self.assertEqual(SPELL_ITEM_ENCHANTMENT_LOCALE_GROUPS["Name"], 14)
        self.assertEqual(ITEM_LIMIT_CATEGORY_LOCALE_GROUPS["Name"], 1)

    def test_string_decoding_and_block_scan(self) -> None:
        block = b"\x00hello\x00mundo\x00"
        self.assertEqual(read_dbc_string(block, 1), "hello")
        self.assertEqual(read_dbc_string(block, 7), "mundo")
        self.assertEqual(read_dbc_string(block, 0), "")
        fields = [0] * 20
        fields[0] = 1
        fields[6] = 7
        self.assertEqual(get_localized_string(fields, 0, "enUS", block), "hello")
        self.assertEqual(get_localized_string(fields, 0, "esES", block), "mundo")
        self.assertEqual(find_nonempty_locales(fields, 0, block), {0: "hello", 6: "mundo"})

    def test_repository_spell_and_enchantment_locales(self) -> None:
        spell = read_dbc(ROOT / "dbc" / "Spell.dbc")
        spell_rows = spell.id_map()
        for spell_id, english, spanish in (
            (90051, "Glyph of Magical Rend", "Glifo de Desgarro mágico"),
            (90200, "First Oath", "Primer Juramento"),
        ):
            fields = unpack_record(spell_rows[spell_id])
            self.assertEqual(
                get_localized_string(
                    fields, SPELL_LOCALE_GROUPS["Name"], "enUS", spell.string_block
                ),
                english,
            )
            self.assertEqual(
                get_localized_string(
                    fields, SPELL_LOCALE_GROUPS["Name"], "esES", spell.string_block
                ),
                spanish,
            )
            # The SQL-labelled esES slot (offset 9) is not the client esES slot.
            self.assertNotEqual(
                dbc_locale_field(SPELL_LOCALE_GROUPS["Name"], "esES"),
                sql_locale_field(SPELL_LOCALE_GROUPS["Name"], "esES"),
            )

        enchant = read_dbc(ROOT / "dbc" / "SpellItemEnchantment.dbc")
        enchant_rows = enchant.id_map()
        fields = unpack_record(enchant_rows[3900])
        self.assertEqual(
            get_localized_string(
                fields, SPELL_ITEM_ENCHANTMENT_LOCALE_GROUPS["Name"], "enUS", enchant.string_block
            ),
            "Soft Copper Rivets",
        )
        self.assertEqual(
            get_localized_string(
                fields, SPELL_ITEM_ENCHANTMENT_LOCALE_GROUPS["Name"], "esES", enchant.string_block
            ),
            "Remaches de cobre blando",
        )

        category = read_dbc(ROOT / "dbc" / "ItemLimitCategory.dbc")
        category_rows = category.id_map()
        fields = unpack_record(category_rows[100])
        self.assertEqual(
            get_localized_string(
                fields,
                ITEM_LIMIT_CATEGORY_LOCALE_GROUPS["Name"],
                "enUS",
                category.string_block,
            ),
            "Burning Forge Rings",
        )
        self.assertEqual(
            get_localized_string(
                fields,
                ITEM_LIMIT_CATEGORY_LOCALE_GROUPS["Name"],
                "esES",
                category.string_block,
            ),
            "Anillos de la Forja Ardiente",
        )

    def test_repository_spell_item_enchantment_es_locales_complete(self) -> None:
        path = ROOT / "dbc" / "SpellItemEnchantment.dbc"
        enchant = read_dbc(path)
        enchant_rows = enchant.id_map()
        name = SPELL_ITEM_ENCHANTMENT_LOCALE_GROUPS["Name"]
        missing_en = []
        missing_es = []
        for record_id, raw in enchant_rows.items():
            fields = unpack_record(raw)
            if not get_localized_string(
                fields, name, "enUS", enchant.string_block
            ):
                missing_en.append(record_id)
            if not get_localized_string(
                fields, name, "esES", enchant.string_block
            ):
                missing_es.append(record_id)
        # Row 88 has no name in the 3.3.5a base table in any locale.
        self.assertEqual(missing_en, [88])
        self.assertEqual(missing_es, [88])

        for record_id, spanish in (
            (2564, "+15 agilidad"),
            (3003, "+34 poder de ataque y +16 índice de golpe"),
            (3879, "+10 todas las estadísticas"),
        ):
            fields = unpack_record(enchant_rows[record_id])
            self.assertEqual(
                get_localized_string(
                    fields, name, "esES", enchant.string_block
                ),
                spanish,
            )

        expected_bytes = path.read_bytes()
        for relative in (
            "regular_client/patch-Z.mpq",
            "hd_client/patch-Z.mpq",
        ):
            archive = MPQArchive(ROOT / "client_patches" / relative)
            self.assertEqual(archive.validate(), [], relative)
            self.assertEqual(
                archive.read_file("DBFilesClient\\SpellItemEnchantment.dbc"),
                expected_bytes,
                relative,
            )

    def test_unknown_locale_raises(self) -> None:
        with self.assertRaises(ValueError):
            dbc_locale_field(136, "xxXX")
        with self.assertRaises(ValueError):
            sql_locale_field(136, "xxXX")


if __name__ == "__main__":
    unittest.main()
