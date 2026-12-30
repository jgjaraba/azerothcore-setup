# Classic Alchemy 1–300

Status: implemented in the control repository. World SQL, tracked DBC files,
client patch archives, tooling and documentation are updated; live database
application, server/client DBC deployment and in-game behavior remain human
deployment steps.

## Design contract

- Adds **57 new Alchemy recipes and crafted consumables** (`A001`–`A057`) for
  skill 1–300 and character level 5–60, with English/Spanish names, effects,
  materials and qualities from the shared profession workbook.
  - `A001`–`A039` are trainer recipes taught by the non-specialization
    Alchemy templates from `mod-individual-progression`
    (`data/sql/world/base/professions.sql`): **611** (Journeyman, minimum
    skill <=75: 7 recipes), **612** (Expert, <=150: 14 recipes) and **613**
    (Artisan, all 39 trainer recipes). That module deletes and recreates
    `trainer_spell` for those templates; reapply this feature's SQL after
    updating the module.
  - `A040`–`A057` are level-300 recipes taught by bind-on-pickup **formula
    items** (`Receta: …` in Spanish), class `9`, subclass `6`,
    `RequiredSkill=171`, `RequiredSkillRank=300`, Alchemy 300 required and
    `ITEM_FLAG_HIDE_UNUSABLE_RECIPE` (`0x02000000`) set so players without the
    profession do not see unusable recipes; BoP recipe items are also hidden
    from players who already know the recipe by the core's native recipe
    loot check. Boss-drop formulas additionally have `conditions` rows
    (`CONDITION_SOURCE_TYPE_CREATURE_LOOT_TEMPLATE=1`, `CONDITION_SKILL=7`,
    Alchemy `171`, skill value `300`) so the drop is visible only to players
    with base Alchemy 300 as required by the workbook's loot rule.
    - Vendor formulas (7): `A040`/`A041` from Quartermaster Miranda Breechlock
      (`11536`, Argent Dawn `529`, Honored `5` 5 gold / Revered `6` 8 gold),
      `A042`/`A043` from Lokhtos Darkbargainer (`12944`, Thorium Brotherhood
      `59`, Honored `5` 5 gold / Friendly `4` 3 gold), `A044`/`A045` from Mishta
      (`15179`, Cenarion Circle `609`, Honored `5` 5 gold / Revered `6` 8 gold)
      and `A052` from Rin'wosho the Trader (`14921`, Zandalar Tribe `270`,
      Honored `5` 6 gold).
    - Boss-drop formulas (11): `A046` Gandling (`1853`) 25%, `A047`
      Drakkisath (`10363`) 25%, `A048` Hydrospawn (`13280`) 20%, `A049`
      Golemagg (`11988`) 40%, `A050` Magmadar (`11982`) 40%, `A051`
      Vaelastrasz (`13020`) 50%, `A053` Thekal (`14509`) 30%, `A054` Kurinnaxx
      (`15348`) 40%, `A055` Ossirian (`15339`) 50%, `A056` Chromaggus
      (`14020`) 45% and `A057` Drakkisath's master Dagran Thaurissan (`9019`)
      25%. Each row is one shared loot roll, maximum one copy per kill, with
      its matching `conditions` drop row. The workbook's `0.25`/`0.2` etc. are
      per-kill probabilities (25%/20% etc.), verified by its own "5 kills"
      cumulative column; they are stored as percentages in
      `creature_loot_template.Chance`.
- **Consumable model (native 3.3.5a mechanics, no module or core patch):**
  - Battle and guardian elixirs are 1-hour buffs, lost on death and mutually
    exclusive within their category. They are registered in the native
    `spell_group` groups `1` (battle) and `2` (guardian). Guardian and battle
    elixirs can coexist. Flasks (`A049`–`A051`, `A054`–`A055`) are registered
    in **both** groups, so they replace/block both elixir slots; they persist
    through death via `SPELL_ATTR3_ALLOW_AURA_WHILE_DEAD` (`0x00100000`).
  - Potions are class `0` subclass `1` (`Item::IsPotion()`), share the native
    spell category `4` 60-second cooldown and the core's 3.3.5a in-combat
    potion lockout. Timed potion buffs last 15–30 seconds per the workbook.
    New crafted item rows mirror native item-level cooldown fields
    (`spellcooldown_1=0`; potions `spellcategory_1=4`,
    `spellcategorycooldown_1=60000`; elixirs/flasks `spellcategory_1=79`,
    `spellcategorycooldown_1=3000`).
  - Instant restore potions use native heal (`10`) and energize (`30`)
    effects; exact amounts use `EffectBasePoints = amount - 1`.
  - `A030` Focus Potion is a 10-second native channeled aura (`SPELL_AURA_-
    PERIODIC_ENERGIZE`, `EffectAuraPeriod_1=2000`, 5 ticks of 260 mana = 1300),
    blocked in combat (`SPELL_ATTR0_NOT_IN_COMBAT_ONLY_PEACEFUL`), auto-sits
    and interrupts when standing/moving/taking damage
    (`AuraInterruptFlags=NOT_SEATED|NOT_ABOVEWATER|MOVE|TAKE_DAMAGE`,
    `InterruptFlags=MOVEMENT`, `ChannelInterruptFlags=31756`). The item is
    consumed at cast start.
  - Rating effects use native 3.3.5a `SPELL_AURA_MOD_RATING` (`189`) masks:
    physical hit = melee+ranged (`96`), spell hit = spell (`128`), crit =
    melee+ranged (`768`), haste = melee+ranged+spell (`917504`), defense =
    `2`, dodge = `4`, expertise = `8388608`. Armor uses aura `22` misc `1`;
    Fire/Nature resistance use aura `22` misc `4`/`8`. Attack power uses paired
    auras `99`/`124`; spell power uses paired auras `13`/`135` with school mask
    `126`.
- **Deliberate design choices / deviations from the workbook:**
  - `SkillLineAbility` trivial thresholds for all new recipes are clamped to
    the classic cap `300` (`High = min(skill + 30, 300)`,
    `Low = min(skill + 10, High - 1)`) to prevent skill-ups past the classic
    cap; the workbook lists values above 300 for skill 290–300 recipes.
  - The workbook's model items/icons were not supplied for new consumables;
    existing classic potion/elixir/flask item display IDs and existing spell
    icons/visuals are reused. No new textures/models are added.
  - New crafted consumables are tradeable (`bonding=0`), stack to `20`
    (flasks `5`), and use an explicit classic-tier vendor sell price
    (`max(5, skill * 5 + (quality - 1) * 1000)` copper), since the workbook
    does not specify sell prices.
  - Formula items reuse the classic recipe icon display ID `15274` and keep
    `Flags = 0x02000000 | 0x40` (`HIDE_UNUSABLE_RECIPE` + `PLAYERCAST`).
  - Formula drop chance is converted from the workbook's fraction to percent
    (`0.25` → `25.0`), and capped at one shared copy per kill rather than a
    per-player drop.
  - The workbook's `Dosis` columns are implemented as
    `EffectBasePoints_1 = dose - 1` on the recipe spells (`dose` items created).
- Adjusts **33 existing classic Alchemy recipes/items** (`R001`–`R033`),
  preserving character use level, effect duration and learning source:
  - All 33 recipe spells receive the workbook's final reagent arrays and yield
    (`EffectBasePoints_1 = dose - 1`).
  - 18 adjusted items receive **private use-spell clones** in new-content IDs
    `90914`–`90931` (one per `R` key in workbook order: `R001`→`90914`,
    `R003`→`90915`, `R004`→`90916`, `R005`→`90917`, `R006`→`90918`,
    `R007`→`90919`, `R009`→`90920`, `R010`→`90921`, `R011`→`90922`,
    `R013`→`90923`, `R014`→`90924`, `R015`→`90925`, `R016`→`90926`,
    `R018`→`90927`, `R019`→`90928`, `R020`→`90929`, `R021`→`90930`,
    `R030`→`90931`) with updated effect values: `R001` heal 80–100, `R003`
    +65 armor, `R004` mana 150–190, `R005` heal 165–205, `R006` 4 health/5s,
    `R007` mana 300–380, `R009` heal 330–410, `R010` +175 armor, `R011`
    9 health/5s, `R013` heal 555–695, `R014` mana 500–630, `R015`
    16 health/5s, `R016` mana 800–1000, `R018` +285 armor, `R019` heal
    850–1050, `R020` mana 1150–1450, `R021` heal 1300–1700, `R030` mana
    1600–2100. The 18 existing items are repointed through
    `item_template.spellid_1`; the base use spells stay byte-identical to the
    base DBC, so other items/creatures sharing them (for example `440` is
    also used by item `4596`, `2023` by `35287`, `4042` by `18839`, `17530`
    by `18841`, and `17531`/`17534` by multiple later potions) are not
    changed. The six guardian-elixir clones (`90915`, `90918`, `90921`,
    `90922`, `90925`, `90927`) also join native `spell_group` `2` to preserve
    their exclusivity. `R002`, `R008`, `R012`, `R017`, `R022`–`R029` and
    `R031`–`R033` keep their "same effect" reference values.
  - All 33 recipe `SkillLineAbility` rows set `MinSkillLineRank` to the
    workbook's Alchemy skill column (for example `2330`/`2329`/`7183` remain
    `1`, `3447` becomes `110`, flasks become `300`). Existing colour
    thresholds (`TrivialSkillLineRankLow/High`) and `AcquireMethod` are
    preserved because the workbook only proposes the skill value for existing
    recipes.
  - 15 existing recipe spells taught by the module's Alchemy trainer templates
    `611`/`612`/`613` receive updated `trainer_spell.ReqSkillRank` values
    (26 underlying trainer rows across the three cumulative templates; one
    absolute `UPDATE` per spell, with exact `SpellId = <id> AND TrainerId IN
    (611,612,613)` predicates). Existing recipe learning sources/templates
    (including drop-only formulas and `R012` staying on template `613`) are
    not moved or recreated.
  - `R012` (`Recipe: Elixir of Fortitude`, item `3830`) also gets
    `RequiredSkillRank=140` in `item_template`, aligning the recipe item with
    the updated skill requirement (its base `175` otherwise rejected learning
    at skill 140–174).
  - Existing potion cooldowns are preserved; only new potions are normalized
    to the shared 60-second category cooldown.
- No new crafting materials, NPCs, modules or core source patches are added.

## Ownership and files

Paths are relative to the repository root unless explicitly noted.

| Layer | Files / paths | Responsibility |
|---|---|---|
| World SQL | `data/sql/custom/db_world/classic_alchemy_recipes.sql` | New consumables, formula items, locales, item DBC overlay, recipe/use spells plus 18 private use-spell clones, SkillLineAbility, trainer rows, vendor rows, boss formula drops, 11 loot `conditions` and native battle/guardian/flask `spell_group` rows |
| World SQL | `data/sql/custom/db_world/classic_alchemy_rebalance.sql` | 33 existing `spell_dbc` recipe overlay rows/updates (reagents/yield), 19 `item_template` updates (18 item repoints to private use-spell clones + `R012` recipe skill rank), 33 `skilllineability_dbc` minimum-skill updates and 15 `trainer_spell` requirement updates |
| World manifest | `data/sql/custom/db_world/manifest.txt` | Registers both SQL files after Classic Tailoring |
| DBC / client assets | `dbc/Item.dbc`, `dbc/Spell.dbc`, `dbc/SkillLineAbility.dbc` | Tracked server/client DBC resources aligned with SQL overlays |
| Client patches | `client_patches/regular_client/patch-Z.mpq`, `client_patches/hd_client/patch-Z.mpq` | Carry updated `Item.dbc` and `SkillLineAbility.dbc` |
| Client patches | `client_patches/patch-enUS-Z.mpq`, `client_patches/patch-esES-Z.mpq` | Carry the canonical bilingual `Spell.dbc` with new and modified rows; byte-identical |
| Tooling | `scripts/agent/profession_specs/classic-alchemy-1-300.json`, `scripts/agent/validate_profession_feature.py`, `scripts/tests/test_profession_validator.py` | Alchemy spec and reusable existing-update validation for `spell_dbc`, `item_template`, `skilllineability_dbc`/`trainer_spell` (with exact configured trainer-set validation) |
| Documentation | `docs/project/features/classic-alchemy-1-300.md`, `docs/project/CUSTOM-CONTENT.md`, `docs/project/components/custom-world-sql.md`, `docs/project/components/client-assets.md`, indexes, reference and learnings | Design, IDs, contracts and evidence |

## Identifier allocation

Follow [`../decisions/ADR-0008-custom-id-allocation-policy.md`](../decisions/ADR-0008-custom-id-allocation-policy.md).
Blocks are recorded in [`../CUSTOM-CONTENT.md`](../CUSTOM-CONTENT.md).

| Namespace | Block / IDs | Status | Evidence / contract |
|---|---|---|---|
| `item_template` / `Item.dbc` | reserved `92700`–`92799`; used `92700`–`92774` | active | 75 items: crafted `92700`–`92756` (`A001`–`A057`) and formula items `92757`–`92774` (`A040`–`A057`) |
| `spell_dbc` / `Spell.dbc` | reserved `90800`–`90999`; used `90800`–`90931` | active | 57 recipe spells `90800`–`90856`, 57 use spells `90857`–`90913` and 18 private use-spell clones `90914`–`90931` for adjusted existing items |
| `skilllineability_dbc` / `SkillLineAbility.dbc` | reserved `30700`–`30799`; used `30700`–`30756` | active | 57 recipe rows (skill `171`) |
| `spell_group` | existing group IDs `1` and `2`, new spells `90857`–`90913` plus six clone IDs in `90914`–`90931` | active | 50 new membership rows (battle elixirs + flasks in group 1, guardian elixirs + flasks in group 2, plus six guardian-elixir clones in group 2) |
| `conditions` | `SourceTypeOrReferenceId=1`; the 11 boss loot entries / formula items | active | 11 drop rows requiring `CONDITION_SKILL` Alchemy `171` >= `300`; no numeric block needed |
| `npc_vendor` | existing vendors `11536`, `12944`, `15179`, `14921`; formula items `92757`–`92762`, `92769` | active | 7 new vendor rows; no new NPC IDs |
| `creature_loot_template` | bosses `1853`, `10363`, `13280`, `11988`, `11982`, `13020`, `14509`, `15348`, `15339`, `14020`, `9019`; formulas `92763`–`92768`, `92770`–`92774` | active | 11 new formula drop rows; no new creature IDs |

New IDs follow the source `Annn` key: crafted item `92700 + (nnn - 1)`,
recipe spell `90800 + (nnn - 1)`, use spell `90857 + (nnn - 1)`,
SkillLineAbility `30700 + (nnn - 1)`, formula item
`92757 + (nnn - 40)` for `A040`–`A057`, and private adjusted-item use
spell clones `90914 + index` for the 18 R keys in workbook order
(`R001`→`90914` … `R030`→`90931`).

Collision checks: `check_custom_id.py` returned no tracked evidence for
`item_template` `92700`–`92799`, `spell_dbc` `90800`–`90999`,
`skilllineability_dbc` `30700`–`30799`; live DEV/MySQL and module checks
remain pending because no DEV database is reachable in this host. The
`spell_dbc` block is reserved as a 200-ID aligned block because 57 recipes,
57 use spells and 18 private existing-item use clones require 132 IDs.

## Database contract

- World SQL files and manifest positions: `classic_alchemy_recipes.sql` (item
  33), `classic_alchemy_rebalance.sql` (item 34), both after Classic Tailoring.
- `classic_alchemy_recipes.sql` is transactional and idempotent for its owned
  data: it deletes only its item range `92700`–`92774`, locales, item DBC
  overlay rows, new spell range `90800`–`90931`, SkillLineAbility range
  `30700`–`30756`, its trainer rows for templates `611`/`612`/`613` in
  `90800`–`90838`, its 7 vendor rows, its 11 creature loot rows, its 11
  boss-formula `conditions` rows and its `spell_group` rows for
  `90857`–`90931` before recreating them.
- Required base tables/data: `item_template`, `item_template_locale`,
  `item_dbc`, `spell_dbc`, `skilllineability_dbc`, `trainer_spell`,
  `npc_vendor`, `creature_loot_template`, `conditions`, `spell_group`,
  `spell_group_stack_rules` (base groups 1/2 rules), Alchemy skill line `171`,
  module trainer templates `611`/`612`/`613` from
  `mod-individual-progression`, base material item IDs, existing vendor IDs,
  affected existing item IDs and boss entries above.
- `classic_alchemy_rebalance.sql` applies absolute idempotent updates:
  - 33 existing `spell_dbc` recipe rows (final reagents and
    `EffectBasePoints_1`), seeded with `INSERT IGNORE` overlay rows;
  - 19 existing `item_template` rows: 18 `spellid_1` repoints to the private
    use-spell clones and `3830` `RequiredSkillRank=140`;
  - 33 existing `skilllineability_dbc` rows with final `MinSkillLineRank`;
  - 15 `trainer_spell` `ReqSkillRank` updates across templates `611`/`612`/
    `613` (`WHERE SpellId = <recipe> AND TrainerId IN (611,612,613)`).
- **Rollback/removal:** delete the owned new rows/blocks listed above, restore
  tracked DBC and patch archives from the previous revision, and **restore the
  33 affected `spell_dbc` recipe rows, 19 `item_template` rows, 33
  `skilllineability_dbc` rows and 15 `trainer_spell` requirement updates (26
  underlying trainer rows) from backup or inverse SQL**. Deleting new IDs alone
  is insufficient; the golden rollback source is the pre-change base rows
  backup or inverse SQL update for each affected ID. The 18 base use spells
  are not touched and need no rollback update.
- No character-database migration, module or core patch is required beyond
  normal world SQL application and DBC/client deployment.

## DBC and client contract

| Asset / DBC | Records / rows | Server / client requirement | Evidence or deployment status |
|---|---|---|---|
| `Item.dbc` | 75 new rows `92700`–`92774` | Required on server and both root client patches | Present in tracked `dbc/Item.dbc` and both root patches; deployment unverified |
| `Spell.dbc` | 132 new rows `90800`–`90931` (57 recipes, 57 use spells, 18 private clones `90914`–`90931`); 33 existing recipe rows receive SQL updates (24 differ from base after no-op updates) | Required on server and client | Present in tracked bilingual `dbc/Spell.dbc` and both byte-identical locale patches; base use spells unchanged; deployment unverified |
| `SkillLineAbility.dbc` | 57 new rows `30700`–`30756`; 33 existing rows receive `MinSkillLineRank` updates (30 differ from base) | Required on server and both root client patches | Present in tracked DBC and both root patches; deployment unverified |
| `spell_dbc` SQL overlay | 132 new rows + 33 existing recipe seed/update rows | Server world-table overlay matching tracked DBC | Present in SQL; live application pending |
| `skilllineability_dbc` SQL overlay | 57 new rows + 33 existing seed/update rows | Server world-table overlay matching tracked DBC | Present in SQL; live application pending |

- Locale coverage: `item_template_locale` esES rows for all 75 new items;
  formula names use `Receta: <nombre>` and descriptions
  `Te enseña a crear <nombre>.`; `Spell.dbc` enUS/esES names and descriptions
  for all 57 use spells (recipe spells have bilingual names and empty
  descriptions); new Spanish strings are written only to real client slots
  `+0`/`+6` in tracked DBC and duplicated into positional `+6` and SQL-labeled
  `*_Lang_esES` `+9` columns in overlays.
- Visual/UI assets: new consumables reuse existing classic potion/elixir/flask
  item display IDs and SpellIcon/SpellVisual IDs; formula items reuse display
  ID `15274`; no new textures or models are added.
- Human deployment remains required for applying SQL to `acore_world`,
  synchronizing server `bin/dbc` files (`Item.dbc`, `Spell.dbc`,
  `SkillLineAbility.dbc`) and distributing the four client patch archives;
  static repository checks cannot prove an installed server/client copy.

## Validation

Performed in this repository checkout:

- [x] ID collision checks with `python3 scripts/agent/check_custom_id.py`
  (`check`/`suggest` for `item_template` `92700`–`92799`, `spell_dbc`
  `90800`–`90999`, `skilllineability_dbc` `30700`–`30799`); pre-allocation
  checks found no prior tracked evidence, the blocks are recorded in
  `CUSTOM-CONTENT.md`, and post-implementation checks report them occupied only
  by this feature. Live DEV/MySQL and module checks remain pending (no DEV
  database reachable).
- [x] `python3 scripts/agent/validate_profession_feature.py --spec
  scripts/agent/profession_specs/classic-alchemy-1-300.json` passed with the
  final SQL/DBC/patch/doc artifacts (rows/counts, recipes/items, reagents,
  starter/formula split, trainer sets, SLA thresholds, disenchant tiers,
  locale slots, DBC/SQL overlays, existing-update scope/values and rollback
  docs, client patch parity).
- [x] `python3 -m unittest discover -s scripts/tests -v` passed, including the
  new validator coverage for `skilllineability_dbc`/`item_template` updates
  and exact configured `trainer_spell` trainer-set validation (negative tests
  for wrong trainer IDs and extra `OR` predicates).
- [x] `bash scripts/apply-db-world.sh --validate` passed via Git Bash with an
  LF-normalized manifest copy (this Windows checkout has CRLF) and both SQL
  files registered in `manifest.txt`.
- [x] `python3 scripts/mpq_tool.py validate` passed for all four client patch
  archives, `--expect-member` checks passed for `Item.dbc`,
  `SkillLineAbility.dbc` and `Spell.dbc`, and locale patch
  `compare --byte-identical --fail-on-diff` passed.
- [x] Workbook cross-check: 57 new recipes/items, 39 trainer recipes
  (7/14/39 trainer rows = 60), 18 formula items (7 vendor + 11 drop rows +
  11 matching Alchemy-300 `conditions` rows), 132 new spells (57 recipe + 57
  use + 18 private existing-item use clones), 57 SLA rows, 50 spell_group
  membership rows, 33 existing recipe reagent/yield updates, 19 existing
  `item_template` updates (18 clone repoints + `3830` skill rank), 33
  existing SLA updates, 15 trainer requirement updates.
- [x] DBC round-trip checks: record counts, headers, string blocks, unchanged
  base use-spell preservation and expected new/modified IDs in `Item.dbc`
  (+75), `Spell.dbc` (+132, 33 absolute `spell_dbc` recipe update targets,
  24 with distinct final bytes, base use spells byte-identical) and
  `SkillLineAbility.dbc` (+57 and 33 absolute `MinSkillLineRank` targets, 30
  with distinct final bytes); new Spanish strings verified in real 3.3.5a DBC
  slots and SQL overlays verified at positional and labeled esES columns.

Pending human/live checks:

- [ ] Apply the world SQL manifest to `acore_world` twice and inspect rows and
  `worldserver` logs.
- [ ] Deploy updated server DBC files to `env/dist/bin/dbc` and test both
  regular and HD clients with `enUS`/`esES` patches.
- [ ] Verify in DEV that the 18 adjusted existing items point to clones
  `90914`–`90931`, the 19 `item_template` updates applied, the base use
  spells remain unchanged, and confirm the installed
  `mod-individual-progression` trainer rows for templates `611`/`612`/`613`
  receive the rebalance updates; reapply both SQL files after module updates.
- [ ] In-game acceptance matrix: trainer learning costs/skill-ups for
  `A001`–`A039`; formula vendor reputation/price/stock for `A040`–`A045`,
  `A052`; boss formula drops gated to Alchemy 300 by `conditions` and
  BoP/non-alchemist/known-recipe visibility for `A046`–`A051`, `A053`–`A057`;
  all material consumption and yields; item names/icons/locales/qualities;
  item-level potion/elixir cooldowns; battle/guardian elixir exclusivity and
  battle+guardian coexistence; flask replacement of both elixir slots,
  blocking of elixirs while active and persistence through death; potion
  shared 60-second cooldown and in-combat lockout; `A030` Focus Potion
  out-of-combat/sitting/channel/interruption/5-tick behavior; all existing
  `R001`–`R033` effect ranges, reagent costs, yields and skill requirements
  (including learning `3830` at skill 140).

## Deployment and update notes

- Required deployment order: apply the world manifest (or the two new SQL files
  in listed order) while the server is stopped; deploy tracked DBC files to
  the server DBC directory; distribute `patch-Z.mpq` (regular or HD) plus the
  matching locale patch (`patch-enUS-Z.mpq` or `patch-esES-Z.mpq`); start the
  worldserver.
- Dependencies likely to drift: base `Item.dbc`/`Spell.dbc`/
  `SkillLineAbility.dbc`, `mod-individual-progression` Alchemy trainer
  templates `611`/`612`/`613` and their `professions.sql` regeneration,
  `spell_group` base groups `1`/`2`, vendor/boss entries, existing adjusted
  item IDs (`118`, `858`, … `13446`, `3830`) and base material item IDs.
  Re-check generated rows after upstream/client/module baseline
  updates. Because `professions.sql` recreates `trainer_spell` for the `6xx`
  templates, reapply `classic_alchemy_recipes.sql` and
  `classic_alchemy_rebalance.sql` after module updates.
- Removal/rollback: delete owned new rows/blocks, restore tracked DBC and
  patch archives from the previous revision, and restore the 33 affected base
  `spell_dbc` recipe rows, 19 `item_template` rows, 33 `skilllineability_dbc`
  rows and 15 trainer requirement updates from backup or inverse SQL. No
  module or core source patch is involved; the 18 base use spells are never
  modified.
- Evidence labels: repository assets are TRACKED/static-validated; live
  database, client patch installation and in-game behavior remain UNKNOWN
  pending human validation.

## Limitations / debt

- **Module trainer dependency:** trainer rows target
  `mod-individual-progression` templates `611`/`612`/`613`; re-running that
  module's `professions.sql` resets both new trainer rows and existing
  requirement updates. Stock AzerothCore Alchemy trainer templates are not
  targeted.
- **Existing skill thresholds:** for existing `R001`–`R033` recipes the skill
  adjustments are `MinSkillLineRank`, trainer `ReqSkillRank` and `R012`'s
  recipe item `RequiredSkillRank`; existing colour thresholds are preserved
  as the workbook provides no new curve for them. `R012` remains on the
  existing Artisan template `613` even after its skill requirement drops to
  140, preserving its original learning source; its recipe item `3830` is
  aligned to `RequiredSkillRank=140`.
- **Formula visibility gate:** the core's `ITEM_FLAG_HIDE_UNUSABLE_RECIPE`
  check alone only verifies the player has the Alchemy skill and does not know
  the recipe; the 11 boss drops therefore also carry `conditions`
  `CONDITION_SKILL` rows requiring base Alchemy `171` >= `300`. The known
  recipe check remains the native BoP loot check. Static base-data inspection
  confirmed the six shared base use spells (`440`, `2023`, `4042`, `17530`,
  `17531`, `17534`); all 18 adjusted items now use private clones instead of
  mutating those shared rows.
- **Visual reuse:** new consumables and formulas reuse existing display,
  spell icon and spell visual IDs; no bespoke artwork is introduced.
- Existing deployment gaps `DEBT-004` and `DEBT-007` still apply to server
  DBC and client patch parity; see [`../debt/REGISTER.md`](../debt/REGISTER.md).

## References

- [`../CUSTOM-CONTENT.md`](../CUSTOM-CONTENT.md)
- [`../reference/profession-recipe-contract.md`](../reference/profession-recipe-contract.md)
- [`../components/custom-world-sql.md`](../components/custom-world-sql.md)
- [`../components/client-assets.md`](../components/client-assets.md)
- [`data/sql/custom/db_world/classic_alchemy_recipes.sql`](../../../data/sql/custom/db_world/classic_alchemy_recipes.sql)
- [`data/sql/custom/db_world/classic_alchemy_rebalance.sql`](../../../data/sql/custom/db_world/classic_alchemy_rebalance.sql)
