# Classic Blacksmithing 1–300

Status: implemented in the control repository. Server SQL, tracked DBCs,
client patch archives and static checks are updated; live database
application, server/client DBC deployment and in-game behavior remain human
deployment steps.

## Design contract

- Adds **112 new trainer-taught Blacksmithing recipes and items** covering
  skill 1–300 and character level 5–60, with English/Spanish names, fixed
  stats, weapon damage/speed, armor/block values, materials and reused model
  display IDs from the source design workbook.
- Each recipe creates one item. New equipment is bind-on-equip. All new
  recipes use the non-specialization Blacksmithing templates provided by
  Grimfeather `mod-individual-progression` (`data/sql/world/base/professions.sql`):
  **616** (Journeyman), **617** (Expert) and **618** (Artisan). They follow
  the module's cumulative tier structure: 616 teaches recipes with minimum
  skill <=75 (16 rows), 617 teaches <=150 (45 rows), and 618 teaches all 112
  classic recipes up to skill 300, for 173 `trainer_spell` rows total.
  Reapply `classic_blacksmithing_recipes.sql` after updating that module,
  because its `professions.sql` recreates `trainer_spell` for those templates.
- Adjusts **104 existing classic Blacksmithing recipes**:
  - 70 change equipment and recipe cost;
  - 28 change only recipe cost;
  - 6 change only equipment.
  - The remaining 155 reviewed recipes are untouched.
- Existing item adjustments preserve names, item level, quality, model,
  binding, requirements and existing spell effects. They update only armor,
  damage/speed, resistances and fixed stat slots from the workbook; block
  values are only set for new shields.
- Adds **10 temporary enhancement consumables** using the native temporary
  item enchantment slot:
  - every application consumes one unit;
  - does not replace permanent enchantments;
  - weapon enhancements compete with poisons, sharpening/weight stones, oils
    and temporary imbues in the weapon temporary-enchant slot;
  - shield enhancements trigger only on block and deal flat damage that does
    not scale with attack power or spell power;
  - the movement-speed enhancement does not stack with other passive movement
    speed increases;
  - effects are removed when changing the enhanced piece.
- **Deliberate deviations from the workbook:**
  - All temporary enhancements last **60 minutes**. The workbook's 30-minute
    entries are normalized to 60 minutes because AzerothCore's native
    `SPELL_EFFECT_ENCHANT_ITEM_TEMPORARY` uses a hardcoded 3600-second default
    and no core patch/module is included.
  - The workbook rule “only one of these ten enhancements per character” is
    intentionally relaxed. No module or core patch is added; different pieces
    can carry their own temporary enhancement, and the native per-piece
    temporary slot handles replacement/competition on the same piece.
- No new module and no core source patch are included.

### Temporary enhancements implemented

| Key | Item | Slot | Effect (all 60 min) |
|---|---|---|---|
| `H009` | Soft Copper Rivets / Remaches de cobre blando | Chest | +15 armor |
| `H017` | Copper Knuckle Guard / Guarda de nudillos de cobre | One-hand weapon | +2 Strength |
| `H026` | Serrated Bronze Clamps / Grapas de bronce dentadas | Shield | 1–2 Physical damage on block |
| `H036` | Marching Counterweight / Contrapeso de marcha | Two-hand weapon | +4 haste rating |
| `H046` | Cold Iron Brace / Abrazadera de hierro frío | Shield | +4 block value |
| `H056` | Tempered Steel Spur / Espolón de acero templado | Boots | +3% movement speed, non-stacking |
| `H064` | Burnished Mithril Clasp / Broche de mitril bruñido | Waist | +6 Stamina |
| `H074` | Fluted Mithril Plate / Placa de mitril estriada | Chest | +70 armor |
| `H084` | Magnetized Thorium Seal / Sello de torio imantado | One-hand weapon | +12 spell power |
| `H092` | Fireheart Rivet / Remache de corazón ígneo | Shield | 8–12 Fire damage on block |

## Ownership and files

Paths are relative to the repository root unless explicitly noted.

| Layer | Files / paths | Responsibility |
|---|---|---|
| World SQL | `data/sql/custom/db_world/classic_blacksmithing_recipes.sql` | New items, locales, item DBC overlay, recipe/use/proc spells, SkillLineAbility, enchantment definitions and trainer rows |
| World SQL | `data/sql/custom/db_world/classic_blacksmithing_rebalance.sql` | Existing item stat/armor/damage updates and recipe reagent updates |
| World manifest | `data/sql/custom/db_world/manifest.txt` | Registers both SQL files after the existing custom SQL |
| DBC / client assets | `dbc/Item.dbc`, `dbc/Spell.dbc`, `dbc/SkillLineAbility.dbc`, `dbc/SpellItemEnchantment.dbc` | Tracked server/client DBC resources aligned with SQL overlays |
| Client patches | `client_patches/regular_client/patch-Z.mpq`, `client_patches/hd_client/patch-Z.mpq` | Carry updated `Item.dbc`, `SkillLineAbility.dbc` and new `SpellItemEnchantment.dbc` |
| Client patches | `client_patches/patch-enUS-Z.mpq`, `client_patches/patch-esES-Z.mpq` | Carry the canonical bilingual `Spell.dbc` with new and modified spell rows |
| Tooling | `scripts/agent/check_custom_id.py`, `scripts/tests/test_check_custom_id.py`, `scripts/agent/validate_profession_feature.py`, `scripts/agent/profession_specs/classic-blacksmithing-1-300.json`, `scripts/lib/dbc_locales.py`, `scripts/lib/mpq.py`, `scripts/mpq_tool.py` | Adds the `spellitemenchantment_dbc` collision domain, reusable locale/MPQ helpers and profession-feature validator |
| Documentation | `docs/project/features/classic-blacksmithing-1-300.md`, `docs/project/CUSTOM-CONTENT.md`, `docs/project/components/*.md`, feature indexes | Design, IDs, contracts and evidence |

## Identifier allocation

Follow [`../decisions/ADR-0008-custom-id-allocation-policy.md`](../decisions/ADR-0008-custom-id-allocation-policy.md).
Blocks are recorded in [`../CUSTOM-CONTENT.md`](../CUSTOM-CONTENT.md).

| Namespace | Block / IDs | Status | Evidence / contract |
|---|---|---|---|
| `item_template` / `Item.dbc` | reserved block `92200`–`92399`; used `92200`–`92311` | active | 112 new items in `classic_blacksmithing_recipes.sql`, `dbc/Item.dbc` and root patches |
| `spell_dbc` / `Spell.dbc` | reserved block `90200`–`90399`; used `90200`–`90324` (recipes `90200`–`90311`, use spells `90312`–`90321`, shield proc auras `90322`–`90323`, speed aura `90324`) | active | 125 new spell rows in `classic_blacksmithing_recipes.sql` and both locale patches |
| `skilllineability_dbc` / `SkillLineAbility.dbc` | reserved block `30200`–`30399`; used `30200`–`30311` | active | 112 recipe rows in `classic_blacksmithing_recipes.sql`, tracked DBC and root patches |
| `spellitemenchantment_dbc` / `SpellItemEnchantment.dbc` | reserved block `3900`–`3999`; used `3900`–`3909` | active | 10 temporary-enhancement rows in `classic_blacksmithing_recipes.sql`, tracked DBC and root patches |

New IDs follow the source key number (`Hnnn`):
`92200 + (nnn - 1)` in `Item.dbc`, `90200 + (nnn - 1)` in `Spell.dbc`, and
`30200 + (nnn - 1)` in `SkillLineAbility.dbc`. Enhancement use spells use
`90312`–`90321` and enchantments `3900`–`3909` in key order `H009`, `H017`,
`H026`, `H036`, `H046`, `H056`, `H064`, `H074`, `H084`, `H092`; shield
procs use `90322`/`90323` and the speed aura uses `90324`. Unspecified
template metadata such as sell price and durability is inherited from the
workbook's referenced model item; all contract-visible fields are overridden
explicitly. Disenchant metadata (`DisenchantID`/`RequiredDisenchantSkill`) is
derived from the new item's actual quality, item level and weapon/shield vs
armor category rather than inherited from the model item.

`spell_dbc` IDs `90200`–`90324` numerically overlap existing project
`creature_template` IDs `90200`–`90325`; namespaces are independent and this is
an intentional cross-domain overlap recorded in `CUSTOM-CONTENT.md`. Existing
IDs are not renumbered.

## Database contract

- World SQL files and manifest position: `classic_blacksmithing_recipes.sql`
  (item 25), `classic_blacksmithing_rebalance.sql` (item 26). Both are
  independent of the other custom SQL files, but require base
  `item_template`/`item_template_locale`, `spell_dbc`, `item_dbc`,
  `skilllineability_dbc`, `spellitemenchantment_dbc` and `trainer_spell`
  tables, `mod-individual-progression` Blacksmithing trainer templates
  616/617/618, and the base items and spells referenced by the workbook.
- `classic_blacksmithing_recipes.sql` is transactional and idempotent for its
  owned ranges: it deletes only its item range, locale rows, item DBC range,
  new spell range, SkillLineAbility range, enchantment range and its trainer
  rows for templates 616/617/618 before recreating them.
- `classic_blacksmithing_rebalance.sql` applies absolute idempotent `UPDATE`s
  to 76 existing `item_template` rows and inserts/updates 98 existing recipe
  `spell_dbc` rows to set final reagent arrays and counts. Existing item spell
  effects are not modified.
- No character-database migration or downtime requirement beyond normal world
  SQL application is needed.
- Temporary enhancements use `SPELL_EFFECT_ENCHANT_ITEM_TEMPORARY` (`54`) with
  `SpellItemEnchantment` definitions; durations use AzerothCore's native
  default of 3600 seconds. No `spell_script_names` rows or module hooks are
  added.

## DBC and client contract

| Asset / DBC | Records / rows | Server / client requirement | Evidence or deployment status |
|---|---|---|---|
| `Item.dbc` | 112 new rows `92200`–`92311` | Required on server and in both root client patches | Present in tracked `dbc/Item.dbc` and both root patches; deployment unverified |
| `Spell.dbc` | 125 new rows `90200`–`90324`; 98 existing recipe rows with new reagents | Required on server and client | Present in tracked bilingual `dbc/Spell.dbc` and both locale patches; deployment unverified |
| `SkillLineAbility.dbc` | 112 new rows `30200`–`30311` (Blacksmithing `164`) | Required on server and client | Present in tracked DBC and both root patches; deployment unverified |
| `SpellItemEnchantment.dbc` | 10 new rows `3900`–`3909` | Required on server and client | Present in tracked DBC and both root patches; deployment unverified |
| `spellitemenchantment_dbc` SQL overlay | 10 rows `3900`–`3909` | Server world-table overlay matching the DBC | Present in `classic_blacksmithing_recipes.sql`; live application pending |

- Locale coverage: `item_template_locale` esES rows for all 112 new items;
  `Spell.dbc` enUS/esES names and descriptions for all new recipes, use spells,
  proc/speed auras and enchantment names. Both locale patches contain the same
  canonical bilingual `Spell.dbc`.
- Visual/UI assets: new items reuse existing model/icon `DisplayID` values;
  no new client textures or models are added. `SpellItemEnchantment.dbc` is
  added to both root patches as a full tracked table with the 10 custom rows.
- Human deployment remains required for applying SQL to `acore_world`,
  synchronizing server `bin/dbc` files and distributing the four client patch
  archives; static repository checks cannot prove an installed server/client
  copy.

## Validation

Performed in this repository checkout:

- [x] ID collision checks via `python scripts/agent/check_custom_id.py check`
  and `suggest` for the new blocks/ranges; no static collision in the tracked
  namespaces (live DEV check remains pending because no DEV database is
  reachable in this host).
- [x] `python -m unittest discover -s scripts/tests -v` passed, including the
  new `spellitemenchantment_dbc` domain test.
- [x] `bash scripts/apply-db-world.sh --validate` (via Git Bash) passed with
  both new SQL files registered in `manifest.txt`.
- [x] Generated SQL row/column counts checked: 112 items, 112 locales, 112
  item DBC rows, 125 new spells, 112 SkillLineAbility rows, 10 enchantment
  rows, 173 trainer rows, 76 item updates and 98 recipe cost rows.
- [x] DBC round-trip checks: record counts, headers, string blocks, unchanged
  row preservation and expected new/modified IDs in `Item.dbc`, `Spell.dbc`,
  `SkillLineAbility.dbc` and `SpellItemEnchantment.dbc`; localized new spell
  strings verified in actual 3.3.5a DBC slots (`enUS`/`esES` at
  `136/142`, `170/176` and `187/193`) and enchantment names at `14/20`, with
  the SQL overlay carrying Spanish in the matching positional and named
  `esES` columns.
- [x] Client patch member checks: all new members decompress to the tracked
  DBC bytes, every unchanged member matches the original extracted bytes,
  both locale patches remain byte-identical, and standard MPQ lookup starting
  from the `TABLE_OFFSET` hash resolves every member (including `(listfile)`)
  with preserved hash placements for unchanged files.
- [x] Reusable validator and archive checks:
  `python scripts/agent/validate_profession_feature.py --spec
  scripts/agent/profession_specs/classic-blacksmithing-1-300.json` passed
  (ranges/counts, recipes/items, reagents, trainers/SLA, disenchant tiers,
  DBC locale slots and SQL overlay duplication, existing-update scope/values
  and rollback docs, client patch parity), and
  `python scripts/mpq_tool.py validate` passed for all four client patch
  archives with locale patch `compare --byte-identical` passing.

Pending human/live checks:

- [ ] Apply the world SQL manifest to `acore_world` twice and inspect rows and
  `worldserver` logs.
- [ ] Deploy updated server DBC files to `env/dist/bin/dbc` and test both
  regular and HD clients with `enUS`/`esES` patches.
- [ ] In-game acceptance matrix: trainer learning costs and skill-ups at
  module templates 616/617/618, crafting all skill bands and material consumption, item stats/damage/armor,
  temporary enhancement slot/competition, shield block procs, movement-speed
  non-stacking, expiration/removal on piece change, item locales and icons.

## Deployment and update notes

- Required deployment order: apply the world manifest (or the two new SQL files
  in listed order) while the server is stopped; deploy tracked DBC files to
  the server DBC directory; distribute `patch-Z.mpq` (regular or HD) plus the
  matching locale patch (`patch-enUS-Z.mpq` or `patch-esES-Z.mpq`); start the
  worldserver.
- Dependencies likely to drift: base `Item.dbc`/`Spell.dbc`/`SkillLineAbility.dbc`
  rows, `mod-individual-progression` trainer templates 616/617/618 and their
  classic rank costs, base recipe spells/items, and AzerothCore's
  temporary-enchant default duration. Re-check generated clones and reagent
  rows after upstream/client/module baseline updates. Reapply
  `classic_blacksmithing_recipes.sql` after updating `mod-individual-progression`,
  because its `professions.sql` recreates `trainer_spell` for 616/617/618.
- Removal/rollback: delete the owned new rows/blocks, restore tracked DBC and
  patch archives from the previous revision, and restore the 76 affected base
  `item_template` rows plus the 98 modified `spell_dbc` rows from backup or
  inverse SQL. Deleting the new ID ranges alone does not revert the existing
  rows updated by `classic_blacksmithing_rebalance.sql`; no module or core
  patch is involved.
- Evidence labels: repository assets are TRACKED/static-validated; live
  database, client patch installation and in-game behavior remain UNKNOWN
  pending human validation.

## Limitations / debt

- Temporary enhancements are intentionally limited to one active temporary
  enchant per piece (native slot), not one of the ten per character; applying a
  second enhancement to the same piece replaces the previous one, while
  different pieces can each have one.
- All ten temporary enhancements use 60-minute duration; the 30-minute values
  in the source workbook are intentionally not implemented without a core
  change.
- Existing deployment gaps `DEBT-004` and `DEBT-007` still apply to server DBC
  and client patch parity; see [`../debt/REGISTER.md`](../debt/REGISTER.md).

## References

- [`../CUSTOM-CONTENT.md`](../CUSTOM-CONTENT.md)
- [`../components/custom-world-sql.md`](../components/custom-world-sql.md)
- [`../components/client-assets.md`](../components/client-assets.md)
- [`data/sql/custom/db_world/classic_blacksmithing_recipes.sql`](../../../data/sql/custom/db_world/classic_blacksmithing_recipes.sql)
- [`data/sql/custom/db_world/classic_blacksmithing_rebalance.sql`](../../../data/sql/custom/db_world/classic_blacksmithing_rebalance.sql)
