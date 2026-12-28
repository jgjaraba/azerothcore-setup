# Classic Jewelry 1–300

Status: implemented in the control repository. World SQL, tracked DBC files,
client patch archives, tooling and documentation are updated; live database
application, server/client DBC deployment and in-game behavior remain human
deployment steps.

## Design contract

- Adds **74 new trainer- or vendor-taught Jewelcrafting recipes and crafted
  items** (`J001`–`J074`) covering skill 1–300 and character level 5–60, with
  English/Spanish names, fixed stats, resistances, materials and reused model
  display IDs from the source design workbook.
  - 53 recipes (`J001`–`J053`) are taught by standard Jewelcrafting trainers
    `111`, `112` and `113` with no specialization restriction. Reviewed against
    Grimfeather `mod-individual-progression`
    (`data/sql/world/base/professions.sql`): that module does not remap
    Jewelcrafting trainer IDs (it only reassigns the classic gathering/crafting
    professions to 6xx templates), so `111`/`112`/`113` remain unchanged; its
    optional phasing SQL hides Jewelcrafting trainers/vendors until TBC.
  - 21 recipes (`J054`–`J074`) are taught by **bind-on-pickup design items**
    (`Boceto: …` in Spanish). The 15 rare designs (`J054`–`J068`) cost 5 gold
    from reputation vendors; the six epic designs (`J069`–`J074`) drop from
    Molten Core bosses at 100% with quantity 1.
- Adds **21 design recipe items** (`92474`–`92494`) using the native recipe
  item pattern: class `9` / subclass `10`, `spellid_1=483` (trigger `0`) and
  `spellid_2=<recipe spell>` (trigger `6`), `RequiredSkill=755`, and
  `RequiredSkillRank` equal to the recipe's minimum skill.
  - Argent Dawn (`529`) Honored (`5`): `J054`–`J059` and `J068`;
    Revered (`6`): `J060`–`J065`; sold by quartermasters `10856`, `10857`
    and `11536`.
  - Thorium Brotherhood (`59`) Honored (`5`): `J066`; sold by `12944`.
  - Cenarion Circle (`609`) Honored (`5`): `J067`; sold by `15179` Mishta.
  - Molten Core boss drops for epic designs `J069`–`J074` (BoP, 100% chance,
    quantity 1, no vendor/reputation/price requirement):
    - Lucifron (`12118`) → `J069`;
    - Magmadar (`11982`) → `J070`;
    - Gehennas (`12259`) → `J071`;
    - Garr (`12057`) → `J072`;
    - Shazzrah (`12264`) → `J073`;
    - Baron Geddon (`12056`) → `J074`.
- Adds **95 item rows** (`92400`–`92494`): 74 crafted items (`92400`–`92473`)
  and 21 design items (`92474`–`92494`). No new crafting material is added.
  Crafted items are:
  - 38 rings, 30 necklaces and 6 figurines/trinkets;
  - quality 2 for `J001`–`J053`, quality 3 for `J054`–`J068`, quality 4 for
    `J069`–`J074`;
  - item level 10–66 and required level 5–60;
  - rings and necklaces bind on equip (`bonding=2`); figurines bind on pickup
    (`bonding=1`), require Jewelcrafting `755` at the recipe's minimum skill
    (`J029` 200, `J030` 205, `J036` 235, `J037` 240, `J046` 285, `J047` 285)
    and are unique-equipped;
  - rings and figurines use `Flags=524288` (`ITEM_FLAG_UNIQUE_EQUIPPABLE`);
    necklaces keep flags `0`;
  - the six epic rings share `ItemLimitCategory=100`
    (`Burning Forge Rings` / `Anillos de la Forja Ardiente`, quantity 1) to
    enforce only one of the six equipped at a time; trades, mail, auction and
    equip changes remain possible because the rings bind on equip.
- Adjusts **47 existing classic Jewelcrafting recipes/items**:
  - 28 existing `item_template` rows update only fixed stat slots (10 stat
    pairs) and preserve names, item level, quality, binding, requirements,
    models, damage, armor, resistances, existing spell effects and random
    properties;
  - 38 existing recipe `spell_dbc` rows update only reagent arrays/counts;
  - 19 entries change both equipment and cost, 19 only cost, 9 only equipment;
  - 27 reviewed recipes are untouched;
  - the three `Pendientes` workbook spells (`20956`, `21780`, `21793`) are
    excluded from the count.
- **Deliberate deviation from the workbook:** the workbook's phase restriction
  for the six epic rings is not implemented; the six epic recipes are obtained
  as 100% BoP drops from six Molten Core bosses instead of being sold by the
  Thorium Brotherhood vendor. No core patch or module is added. Vendor stock
  for the rare designs is unlimited (`maxcount=0`, `incrtime=0`).
- No new module, core source patch, temporary enhancement or new client
  texture/model is included.

## Ownership and files

Paths are relative to the repository root unless explicitly noted.

| Layer | Files / paths | Responsibility |
|---|---|---|
| World SQL | `data/sql/custom/db_world/classic_jewelry_recipes.sql` | New items, locales, item DBC overlay, recipe spells, SkillLineAbility, ItemLimitCategory overlay, trainer rows, vendor rows and Molten Core boss drops |
| World SQL | `data/sql/custom/db_world/classic_jewelry_rebalance.sql` | 28 existing item fixed-stat updates and 38 existing recipe reagent updates |
| World manifest | `data/sql/custom/db_world/manifest.txt` | Registers both SQL files after Classic Blacksmithing |
| DBC / client assets | `dbc/Item.dbc`, `dbc/Spell.dbc`, `dbc/SkillLineAbility.dbc`, `dbc/ItemLimitCategory.dbc` | Tracked server/client DBC resources aligned with SQL overlays |
| Client patches | `client_patches/regular_client/patch-Z.mpq`, `client_patches/hd_client/patch-Z.mpq` | Carry updated `Item.dbc`, `SkillLineAbility.dbc` and the new full `ItemLimitCategory.dbc` |
| Client patches | `client_patches/patch-enUS-Z.mpq`, `client_patches/patch-esES-Z.mpq` | Carry the canonical bilingual `Spell.dbc` with new recipes and 38 modified reagent rows |
| Tooling | `scripts/agent/check_custom_id.py`, `scripts/tests/test_check_custom_id.py`, `scripts/agent/validate_profession_feature.py`, `scripts/agent/profession_specs/classic-jewelry-1-300.json`, `scripts/lib/dbc_locales.py`, `scripts/tests/test_dbc_locales.py`, `scripts/tests/test_profession_validator.py` | Adds `itemlimitcategory_dbc` collision domain, locale group support and reusable vendor/design/material/quality-4 validation |
| Documentation | `docs/project/features/classic-jewelry-1-300.md`, `docs/project/CUSTOM-CONTENT.md`, `docs/project/components/client-assets.md`, `docs/project/components/custom-world-sql.md`, indexes and reference/learnings | Design, IDs, contracts and evidence |

## Identifier allocation

Follow [`../decisions/ADR-0008-custom-id-allocation-policy.md`](../decisions/ADR-0008-custom-id-allocation-policy.md).
Blocks are recorded in [`../CUSTOM-CONTENT.md`](../CUSTOM-CONTENT.md).

| Namespace | Block / IDs | Status | Evidence / contract |
|---|---|---|---|
| `item_template` / `Item.dbc` | reserved `92400`–`92499`; used `92400`–`92494` | active | 95 items: crafted `92400`–`92473`, designs `92474`–`92494`; tracked DBC and root patches |
| `spell_dbc` / `Spell.dbc` | reserved `90400`–`90499`; used `90400`–`90473` | active | 74 new recipe spells in SQL overlay, tracked DBC and both locale patches |
| `skilllineability_dbc` / `SkillLineAbility.dbc` | reserved `30400`–`30499`; used `30400`–`30473` | active | 74 recipe rows (skill `755`) in SQL overlay, tracked DBC and root patches |
| `itemlimitcategory_dbc` / `ItemLimitCategory.dbc` | reserved `100`–`199`; used `100` | active | new category with `Quantity=1` for the six epic rings; base tracked DBC ends at `85`, so `100` is the next 100-aligned boundary under ADR-0008 |
| `creature_loot_template` | existing Molten Core bosses `12118`, `11982`, `12259`, `12057`, `12264`, `12056`, items `92489`–`92494` | active | six new 100% recipe drop rows; not a new ID namespace |
| `npc_vendor` | existing vendors `10856`, `10857`, `11536`, `12944`, `15179`, items `92474`–`92488` | active | 41 new vendor rows for rare designs; no new NPC IDs |

New IDs follow the source key number (`Jnnn`): crafted item
`92400 + (nnn - 1)`, recipe spell `90400 + (nnn - 1)`,
SkillLineAbility `30400 + (nnn - 1)`, and design item
`92474 + (nnn - 54)` for `J054`–`J074`.

## Database contract

- World SQL files and manifest positions: `classic_jewelry_recipes.sql`
  (item 27), `classic_jewelry_rebalance.sql` (item 28). Both follow Classic
  Blacksmithing and have no ordering dependency on earlier custom SQL files.
- `classic_jewelry_recipes.sql` is transactional and idempotent for its owned
  ranges: it deletes only item IDs `92400`–`92494`, locale rows, item DBC
  overlay rows, new spell IDs `90400`–`90473`, SkillLineAbility rows,
  `itemlimitcategory_dbc` row `100`, trainer rows for trainers `111`/`112`/`113`
  in `90400`–`90452`, its vendor rows and its Molten Core boss loot rows before
  recreating them.
- Required base tables/data: `item_template`, `item_template_locale`,
  `item_dbc`, `spell_dbc`, `skilllineability_dbc`, `itemlimitcategory_dbc`,
  `trainer_spell`, `npc_vendor`, `creature_loot_template`, Jewelcrafting skill
  line `755`, trainer IDs `111`/`112`/`113`, faction vendor IDs above, base
  material item IDs and Molten Core boss entries `12118`, `11982`, `12259`,
  `12057`, `12264`, `12056`.
- Recipes use spell effect `24` (`SPELL_EFFECT_CREATE_ITEM`) with
  `EffectItemType_1` pointing to the crafted item. SkillLineAbility uses
  `MinSkillLineRank = minimum skill`, `TrivialSkillLineRankLow = minimum + 10`
  (yellow), `TrivialSkillLineRankHigh = minimum + 30` (gray) and
  `AcquireMethod = 0`.
- `classic_jewelry_rebalance.sql` applies absolute idempotent updates to 28
  existing `item_template` rows (stat columns only) and inserts/updates 38
  existing recipe `spell_dbc` rows (reagent columns only). Existing spell
  effects, item names, levels, quality, models, binding and requirements are
  preserved.
- No character-database migration or downtime requirement beyond normal world
  SQL application is needed.
- **Rollback/removal**: delete the owned new ranges (`item_template`
  `92400`–`92494`, locale, `item_dbc`, `spell_dbc` `90400`–`90473`,
  `skilllineability_dbc` `30400`–`30473`, `itemlimitcategory_dbc` `100`,
  trainer/vendor/boss loot rows), restore tracked DBC files and patch archives
  from the previous revision, and **restore the 28 affected `item_template`
  rows and 38 affected `spell_dbc` rows from backup or inverse SQL**
  (`classic_jewelry_rebalance.sql` is not reverted by deleting new IDs).
  Preserve item spell effects and non-stat metadata when restoring.
- Profession spec:
  `scripts/agent/profession_specs/classic-jewelry-1-300.json`, validated with
  `scripts/agent/validate_profession_feature.py --spec <spec>`.

## DBC and client contract

| Asset / DBC | Records / rows | Server / client requirement | Evidence or deployment status |
|---|---|---|---|
| `Item.dbc` | 95 new rows `92400`–`92494` | Required on server and both root client patches | Present in tracked `dbc/Item.dbc` and both root patches; deployment unverified |
| `Spell.dbc` | 74 new rows `90400`–`90473`; 38 existing recipe rows with updated reagents | Required on server and client | Present in tracked bilingual `dbc/Spell.dbc` and both byte-identical locale patches; deployment unverified |
| `SkillLineAbility.dbc` | 74 new rows `30400`–`30473` (Jewelcrafting `755`) | Required on server and both root client patches | Present in tracked DBC and both root patches; deployment unverified |
| `ItemLimitCategory.dbc` | 1 new row `100` (`Quantity=1`) | Required on server and both root client patches | Present in tracked DBC and added to both root patches; deployment unverified |
| `itemlimitcategory_dbc` SQL overlay | row `100` | Server world-table overlay matching the DBC | Present in `classic_jewelry_recipes.sql`; live application pending |

- Locale coverage: `item_template_locale` esES rows for all 95 new items;
  design names use `Boceto: <nombre>` and descriptions
  `Te enseña a crear <nombre>.`; `Spell.dbc` enUS/esES names for all 74 new
  recipes. New Spell rows write Spanish only to the real client slot `+6`
  (`142`/`159`/`176`/`193`); SQL overlays duplicate Spanish into the
  positional slot and the `*_Lang_esES` column (`+9`). The new
  `ItemLimitCategory` row writes enUS at field `1` and esES at field `7`
  (SQL labeled esES at offset `9`, field `10`), with other slots empty.
- Visual/UI assets: new crafted items reuse existing display IDs from the
  workbook and recipe item display ID `15274` reuses an existing design icon;
  no new textures or models are added.
- Human deployment remains required for applying SQL to `acore_world`,
  synchronizing server `bin/dbc` files (including `ItemLimitCategory.dbc`) and
  distributing the four client patch archives; static repository checks cannot
  prove an installed server/client copy.

## Validation

Performed in this repository checkout:

- [x] ID collision checks with `python3 scripts/agent/check_custom_id.py`
  (`suggest` for `item_template`/`spell_dbc`/`skilllineability_dbc` and
  `check` for `itemlimitcategory_dbc` `100`–`199`; the generic suggester's
  default `90000` start is not base-adjacent, so the recorded `100`–`199`
  block is the next 100-aligned boundary above tracked base max `85` per
  ADR-0008); no tracked collision inside the reserved blocks. DEV/MySQL and
  module/upstream live checks remain pending because no DEV database is
  reachable in this host.
- [x] `python3 -m unittest discover -s scripts/tests -v` passed, including new
  `itemlimitcategory_dbc`, locale and Quality-4 validator tests.
- [x] `bash scripts/apply-db-world.sh --validate` passed with both new SQL
  files registered in `manifest.txt` (run with an LF-normalized copy as
  `MANIFEST`, because the script rejects CRLF line endings in this Windows
  checkout).
- [x] Generated SQL row/column counts checked: 95 items, 95 locales, 95 item
  DBC rows, 74 new recipe spells, 74 SkillLineAbility rows, 1
  ItemLimitCategory overlay row, 159 trainer rows, 41 vendor rows, 6 Molten
  Core boss loot rows, 28 item updates and 38 recipe reagent updates; all
  recipe reagents contiguous and unique; 28 changed items use only stat
  columns; 38 recipe updates use only reagent columns.
- [x] DBC round-trip checks: record counts, headers, string blocks, unchanged
  row preservation and expected new/modified IDs in `Item.dbc`, `Spell.dbc`,
  `SkillLineAbility.dbc` and `ItemLimitCategory.dbc`; localized new strings
  verified in real 3.3.5a DBC slots (`enUS`/`esES`) and SQL overlays verified
  at positional and labeled `esES` columns.
- [x] Client patch member checks: all new/replaced members decompress to the
  tracked DBC bytes, unchanged members match the original extracted bytes,
  both locale patches remain byte-identical, standard MPQ lookup starting from
  `TABLE_OFFSET` resolves every member including `(listfile)`, and preserved
  hash placements/blocks remain intact.
- [x] `python3 scripts/agent/validate_profession_feature.py --spec
  scripts/agent/profession_specs/classic-jewelry-1-300.json` passed
  (ranges/counts, recipes/design items, reagents, trainers/SLA,
  vendor/reputation rows, Molten Core recipe drops, disenchant tiers including
  Quality 4, locale slots, SQL overlays, existing-update scope and rollback
  docs, client patch parity).
- [x] `python3 scripts/mpq_tool.py validate` passed for all four client patch
  archives and `compare --byte-identical --fail-on-diff` passed for the locale
  pair.

Pending human/live checks:

- [ ] Apply the world SQL manifest to `acore_world` twice and inspect rows and
      `worldserver` logs.
- [ ] Deploy updated server DBC files to `env/dist/bin/dbc` (including
      `ItemLimitCategory.dbc`) and test both regular and HD clients with
      `enUS`/`esES` patches.
- [ ] In-game acceptance matrix: trainer learning costs/skill-ups for
      `J001`–`J053`, faction vendor reputation visibility and design learning
      for `J054`–`J068`, Molten Core boss design drops for `J069`–`J074`,
      all material consumption, crafted item stats/resistances/required skill,
      unique-equipped per item and one-of-six epic category limit, disenchant
      behavior, vendor sale/trade/mail/auction of epic rings, item locales and
      icons.

## Deployment and update notes

- Required deployment order: apply the world manifest (or the two new SQL files
  in listed order) while the server is stopped; deploy tracked DBC files to
  the server DBC directory; distribute `patch-Z.mpq` (regular or HD) plus the
  matching locale patch (`patch-enUS-Z.mpq` or `patch-esES-Z.mpq`); start the
  worldserver.
- Dependencies likely to drift: base `Item.dbc`/`Spell.dbc`/`SkillLineAbility.dbc`/
  `ItemLimitCategory.dbc` rows, trainer IDs `111`/`112`/`113`, faction vendor
  IDs, Molten Core boss entries `12118`, `11982`, `12259`, `12057`, `12264`,
  `12056`, base material item IDs and the existing spell_dbc overlay behavior.
  Re-check generated rows after upstream/client baseline updates.
- Removal/rollback: delete owned new rows/blocks, restore tracked DBC and
  patch archives from the previous revision, and restore the 28 affected
  base `item_template` rows plus the 38 modified `spell_dbc` rows from backup
  or inverse SQL. No module or core patch is involved.
- Evidence labels: repository assets are TRACKED/static-validated; live
  database, client patch installation and in-game behavior remain UNKNOWN
  pending human validation.

## Limitations / debt

- The workbook's phase restriction is deliberately not implemented; the six
  epic recipes are dropped by Molten Core bosses and no phase condition is
  added. If Individual Progression phase gating at equip is later required, it
  needs a dedicated core/module contract and build validation.
- The new `ItemLimitCategory.dbc` row must be deployed to the server DBC
  directory as well as both root client patches; an absent client DBC row
  weakens tooltip/equip enforcement display.
- Existing deployment gaps `DEBT-004` and `DEBT-007` still apply to server DBC
  and client patch parity; see [`../debt/REGISTER.md`](../debt/REGISTER.md).

## References

- [`../CUSTOM-CONTENT.md`](../CUSTOM-CONTENT.md)
- [`../reference/profession-recipe-contract.md`](../reference/profession-recipe-contract.md)
- [`../components/custom-world-sql.md`](../components/custom-world-sql.md)
- [`../components/client-assets.md`](../components/client-assets.md)
- [`data/sql/custom/db_world/classic_jewelry_recipes.sql`](../../../data/sql/custom/db_world/classic_jewelry_recipes.sql)
- [`data/sql/custom/db_world/classic_jewelry_rebalance.sql`](../../../data/sql/custom/db_world/classic_jewelry_rebalance.sql)
