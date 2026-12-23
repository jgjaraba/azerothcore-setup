from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

from lib.sql_dump import (  # noqa: E402
    SQLParseError,
    condition_matches,
    parse_condition,
    parse_sql_file,
    parse_sql_text,
)


class SqlDumpParserTests(unittest.TestCase):
    def test_parse_inserts_updates_deletes_and_comments(self) -> None:
        text = """
        -- leading comment with ; inside
        START TRANSACTION;
        DELETE FROM `item_template` WHERE `entry` BETWEEN 92200 AND 92210;
        DELETE FROM `item_template_locale`
            WHERE `ID` BETWEEN 92200 AND 92210 AND `locale` = 'esES';
        INSERT INTO `item_template` (`entry`, `name`, `description`) VALUES
            (92200, 'First Oath', 'Craft''s note; with, punctuation'),
            (92201, 'Second \\'item\\'', 'second');
        UPDATE `spell_dbc` SET `Reagent_1` = 2840, `ReagentCount_1` = 4
            WHERE `ID` = 16993;
        COMMIT;
        /* block comment ; */
        """
        parsed = parse_sql_text(text, "test.sql")
        self.assertEqual(len(parsed.deletes), 2)
        self.assertEqual(len(parsed.inserts), 1)
        rows = parsed.inserts[0].rows
        self.assertEqual(rows[0]["entry"], 92200)
        self.assertEqual(rows[0]["name"], "First Oath")
        self.assertEqual(rows[0]["description"], "Craft's note; with, punctuation")
        self.assertEqual(rows[1]["name"], "Second 'item'")
        self.assertEqual(len(parsed.updates), 1)
        update = parsed.updates[0]
        self.assertEqual(update.table, "spell_dbc")
        self.assertEqual(
            update.assignments, {"Reagent_1": 2840, "ReagentCount_1": 4}
        )
        self.assertEqual(update.where, "`ID` = 16993")
        self.assertTrue(
            condition_matches(
                parsed.deletes[0].where, {"entry": 92205}, path="test.sql"
            )
        )
        self.assertFalse(
            condition_matches(
                parsed.deletes[0].where, {"entry": 92211}, path="test.sql"
            )
        )
        self.assertTrue(
            condition_matches(
                parsed.deletes[1].where,
                {"ID": 92205, "locale": "esES"},
                path="test.sql",
            )
        )
        self.assertFalse(
            condition_matches(
                parsed.deletes[1].where,
                {"ID": 92205, "locale": "enUS"},
                path="test.sql",
            )
        )

    def test_condition_boolean_and_in_and_null(self) -> None:
        row = {"TrainerId": 59, "SpellId": 90205, "locale": "esES", "Flag": None}
        self.assertTrue(
            condition_matches(
                "`TrainerId` IN (58, 59, 60) AND `SpellId` BETWEEN 90200 AND 90311",
                row,
            )
        )
        self.assertFalse(
            condition_matches(
                "(`TrainerId` = 58 OR `SpellId` > 90311) AND `locale` = 'esES'",
                row,
            )
        )
        self.assertTrue(condition_matches("`Flag` IS NULL", row))
        self.assertTrue(condition_matches("`locale` != 'enUS'", row))
        # IN parser must not confuse a BETWEEN AND with the boolean AND.
        parsed = parse_condition(
            "`TrainerId` IN (58,59) AND `SpellId` BETWEEN 90200 AND 90311"
        )
        self.assertIsNotNone(parsed)

    def test_unsupported_syntax_raises(self) -> None:
        with self.assertRaises(SQLParseError):
            parse_sql_text(
                "INSERT INTO `t` (`a`) VALUES (1) ON DUPLICATE KEY UPDATE `a` = 2;",
                "bad.sql",
            )
        with self.assertRaises(SQLParseError):
            parse_sql_text("INSERT INTO `t` VALUES (1);", "bad.sql")
        with self.assertRaises(SQLParseError):
            parse_condition("`a` LIKE 'x%'")

    def test_parse_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "dump.sql"
            path.write_text(
                "START TRANSACTION;\nINSERT INTO `t` (`a`) VALUES (1);\nCOMMIT;\n",
                encoding="utf-8",
            )
            parsed = parse_sql_file(path)
            self.assertEqual(parsed.inserts[0].rows[0]["a"], 1)
            self.assertEqual(len(parsed.other), 2)


if __name__ == "__main__":
    unittest.main()
