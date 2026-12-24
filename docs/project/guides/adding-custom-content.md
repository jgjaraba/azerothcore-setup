# Adding custom content

This guide collects reusable steps that were previously held in separate
legacy notes. It is an authoring checklist, not a replacement for the live
schema or the specific feature contract.

## 1. Check ownership before choosing an ID

1. Read [`../decisions/ADR-0008-custom-id-allocation-policy.md`](../decisions/ADR-0008-custom-id-allocation-policy.md)
   and the technical annex in
   [`../CUSTOM-CONTENT.md`](../CUSTOM-CONTENT.md#referencia-tecnica). The
   inventory is evidence-backed use, not a global reservation.
2. Choose the correct namespace. An item ID, quest ID, spell ID and DBC record
   ID are independent even when the numbers are equal.
3. Obtain a candidate block with
   `python3 scripts/agent/check_custom_id.py suggest --domain <dominio> --size 100`
   and check it with `check --domain <dominio> --id <id>` (or `--range`). Add
   `--dev` on DEV when MySQL access is available and inspect any SQL/text
   mention the tool reports for review.
4. Record the block in `CUSTOM-CONTENT.md` (`Bloques reservados`) before
   implementation, then record individual IDs in the feature contract and
   inventory in the same change. Never silently reuse a retired ID.

Supported checker domains are `item_template`, `spell_dbc`, `quest_template`,
`creature_template`, `creature_guid`, `creature_display`, `gossip`,
`item_extended_cost`, `talent_dbc`, `charstartoutfit_dbc`,
`skillraceclassinfo_dbc`, `glyphproperties_dbc`, `skilllineability_dbc`,
`spellitemenchantment_dbc` and `itemlimitcategory_dbc` (see
`python3 scripts/agent/check_custom_id.py --help`). Domains without a
single mapped world table, such as `gossip`, skip the automatic `--dev` query
with a warning and require manual DEV inspection. To add a namespace, extend
`DOMAINS`/`ALIASES` in `scripts/agent/check_custom_id.py`, add inventory
domain mapping and tests, and document the new domain here and in
`CUSTOM-CONTENT.md`.

## 2. Add a new currency

The following is the project currency pattern used by the raid and dungeon
token SQL files. The Transmog Mark is the exception: `transmog_currency_loot.sql`
uses an `INSERT ... ON DUPLICATE KEY UPDATE` upsert with a different item
quality instead of this temporary-table pattern. Replace `<NUEVO_ID>` with an
ID that has passed the collision check; the old numeric example (`90005`) is
already occupied by the Naxxramas curio.

```sql
DROP TEMPORARY TABLE IF EXISTS `tmp_currency_token`;
CREATE TEMPORARY TABLE `tmp_currency_token` LIKE `item_template`;

INSERT INTO `tmp_currency_token`
SELECT *
FROM `item_template`
WHERE `entry` = 90001; -- existing token used as the template

UPDATE `tmp_currency_token`
SET
    `entry`          = <NUEVO_ID>,
    `class`          = 15,
    `subclass`       = 0,
    `name`           = '<NOMBRE>',
    `Quality`        = 4,
    `area`           = 0,
    `Map`            = 0,
    `Flags`          = 2048,
    `FlagsExtra`     = 0,
    `BuyCount`       = 1,
    `BuyPrice`       = 0,
    `BagFamily`      = 0,
    `SellPrice`      = 0,
    `InventoryType`  = 0,
    `displayid`      = <DISPLAY_ID>,
    `AllowableClass` = -1,
    `AllowableRace`  = -1,
    `ItemLevel`      = 1,
    `RequiredLevel`  = 1,
    `maxcount`       = 0,
    `stackable`      = 200,
    `bonding`        = 1,
    `description`    = '<DESCRIPCION>',
    `VerifiedBuild`  = 0;

INSERT INTO `item_template`
SELECT *
FROM `tmp_currency_token`;

DROP TEMPORARY TABLE `tmp_currency_token`;

-- Optional Spanish locale.
DELETE FROM `item_template_locale`
WHERE `ID` = <NUEVO_ID>
  AND `locale` = 'esES';

INSERT INTO `item_template_locale`
(`ID`, `locale`, `Name`, `Description`, `VerifiedBuild`)
VALUES
(<NUEVO_ID>, 'esES', '<NOMBRE_ES>', '<DESCRIPCION_ES>', 0);
```

If the token is sold by a vendor, create the matching `ItemExtendedCost` DBC
record on the server/client contract as well; an `ExtendedCost` ID is not the
price or the currency item ID. Keep the SQL idempotent and follow the existing
transactional delete/recreate patterns where applicable.

## 3. Add an NPC without custom assets

Use this checklist when reusing an existing model and display:

1. If a new model/display is genuinely required, export/convert the asset,
   create the DBC records, deploy server DBC files to
   `~/azerothcore/env/dist/bin/dbc`, and package the client DBC in
   `DBFilesClient` and the texture in `Textures\BakedNpcTextures` inside an
   MPQ. Verify current DBC layouts before editing.
2. Create the `creature_template` row with the intended flags, trainer/vendor
   data, name and title.
3. Add the model link using the current core schema (`creature_template_model`
   in current project SQL; older notes referred to `creature_model_info`).
4. Add equipment, locale rows, trainer/vendor links and a spawn as needed.
   Prefer unique fixed GUIDs for project-owned spawns; when a project overlay
   inserts spawns without an explicit GUID, document the auto-generated GUID
   pattern and use a stable `Comment` (as `reagent_bank_npc.sql` does) so the
   rows can be identified and rerun safely. Preserve existing module-managed
   spawns.
5. If the file is project world SQL, add it to
   `data/sql/custom/db_world/manifest.txt` in dependency order and update
   [`../components/custom-world-sql.md`](../components/custom-world-sql.md).
6. Update the feature contract and the identifier tables in
   [`../CUSTOM-CONTENT.md`](../CUSTOM-CONTENT.md).
7. Run `scripts/apply-db-world.sh --validate`, apply twice in DEV, restart the
   server and perform the appropriate in-game check. Do not claim deployment or
   in-game validation that was not performed.

## 4. Add profession recipes, items or temporary enhancements

Follow [`../reference/profession-recipe-contract.md`](../reference/profession-recipe-contract.md).

1. Verify the profession's skill line and trainer IDs from live DEV or module
   data; do not infer them from the profession name. Record the spec in
   `scripts/agent/profession_specs/<feature>.json`.
2. Allocate/record blocks in `CUSTOM-CONTENT.md` for items, `Spell.dbc`,
   `SkillLineAbility.dbc` and `SpellItemEnchantment.dbc` if used.
3. Generate one coordinated set: `item_template`, `item_template_locale`
   (`esES`), `item_dbc`/`Item.dbc`, recipe and use `spell_dbc`/`Spell.dbc`,
   `skilllineability_dbc`/`SkillLineAbility.dbc`, optional
   `spellitemenchantment_dbc`/`SpellItemEnchantment.dbc`,
   `itemlimitcategory_dbc`/`ItemLimitCategory.dbc` for shared equip limits,
   and `trainer_spell` rows. Vendor-taught recipes also need a BoP design item
   (`class 9`, `subclass 10`, `spellid_1=483`, `spellid_2=<recipe>` with
   trigger `6`, `RequiredSkill=skill_line_id`) plus `npc_vendor` rows and
   `RequiredReputationFaction`/`RequiredReputationRank` on the design item, or
   `recipe_drops`/`creature_loot_template` rows with zero reputation and price
   for boss-dropped designs; dropped crafting materials need their own
   `item_template`/DBC rows and `creature_loot_template` rows. Keep new-content SQL transactional,
   idempotent with owned-range `DELETE`s before `INSERT`s, and put
   existing-row updates in a separate absolute-update SQL file with documented
   rollback. The spec/validator supports these additions via
   `recipe_item_range`, `material_ids`, `trainer_recipe_range`,
   `vendor_recipes`, `recipe_drops`, `loot_drops`, `extra_tables`,
   `unique_equipped_item_ids`, `skill_required_item_ids` and
   `limit_category_items`.
4. Localization: write Spanish only to the real client DBC slot (esES offset 6
   in each 16-slot block: `Spell.dbc` 136/142, 153/159, 170/176, 187/193;
   `SpellItemEnchantment.dbc` 14/20; `ItemLimitCategory.dbc` 1/7). In
   `spell_dbc`, `spellitemenchantment_dbc` and `itemlimitcategory_dbc` SQL
   overlays duplicate the Spanish string into both the positional slot and the
   `*_Lang_esES` column (offset 9: 145/162/179/196, 23 or field 10). Use
   `scripts/lib/dbc_locales.py`; never assume SQL column labels match DBC
   slots.
5. Update the root `patch-Z.mpq` archives (non-locale DBCs) and both locale
   patches (canonical bilingual `Spell.dbc`, byte-identical) with
   `scripts/mpq_tool.py update`, then validate every archive with
   `scripts/mpq_tool.py validate` and `compare --byte-identical --fail-on-diff`
   between locale patches. The hash lookup starts at `TABLE_OFFSET`, not
   `HASH_A`; unchanged raw blocks/hash slots must be preserved.
6. For temporary enhancements, without a core patch/module use the native
   temporary enchant slot (`Effect_1=54`, 60-minute default duration, per-piece
   exclusivity) and document any deviation from the design workbook.
7. Run `python3 scripts/agent/validate_profession_feature.py --spec <spec>` and
   `scripts/apply-db-world.sh --validate`, then apply twice in DEV and complete
   the in-game matrix in both `enUS` and `esES`.

## 5. Player-facing and client-facing checks

- Confirm any item, spell, display, glyph, talent or currency that crosses the
  database/DBC boundary on both server and client assets.
- Remember that a tracked DBC file is not proof of the installed server copy or
  of the MPQ inside a player's client.
- Update the player-facing catalogue in `CUSTOM-CONTENT.md` when the change is
  visible to players, and record pending deployment or validation gaps there.
- Finish with the checklist in
  [`definition-of-done.md`](definition-of-done.md).
