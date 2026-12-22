# Adding custom content

This guide collects reusable steps that were previously held in separate
legacy notes. It is an authoring checklist, not a replacement for the live
schema or the specific feature contract.

## 1. Check ownership before choosing an ID

1. Read the technical annex in
   [`../CUSTOM-CONTENT.md`](../CUSTOM-CONTENT.md#referencia-tecnica). Treat it as
   an evidence-backed record of use, not a global reservation.
2. Choose the correct namespace. An item ID, quest ID, spell ID and DBC record
   ID are independent even when the numbers are equal.
3. Check tracked project SQL and DBC/MPQ resources, installed module SQL and
   current DEV tables for the target ID or range. An ID absent from one table
   is not proof that it is free.
4. Record the allocation in the feature contract and in
   `CUSTOM-CONTENT.md` in the same change. Never silently reuse a retired ID.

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

## 4. Player-facing and client-facing checks

- Confirm any item, spell, display, glyph, talent or currency that crosses the
  database/DBC boundary on both server and client assets.
- Remember that a tracked DBC file is not proof of the installed server copy or
  of the MPQ inside a player's client.
- Update the player-facing catalogue in `CUSTOM-CONTENT.md` when the change is
  visible to players, and record pending deployment or validation gaps there.
