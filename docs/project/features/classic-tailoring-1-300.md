# Classic Tailoring 1–300

Status: implemented in the control repository. World SQL, tracked DBC files,
client patch archives, tooling and documentation are updated; live database
application, server/client DBC deployment and in-game behavior remain human
deployment steps.

## Design contract

- Adds **59 new Tailoring recipes and crafted items** (`S001`–`S059`) covering
  skill 1–300 and character level 5–60, with English/Spanish names, fixed
  stats, resistances, materials and reused model/icon display IDs from the
  source design workbook.
  - 42 equipment pieces (`S001`–`S030`, `S031`–`S037`, `S038`–`S042`): cloth
    armor (`class 4`, `subclass 1`), item level 10–83. `S001`–`S030` are
    quality 2 and bind on equip; `S031`–`S037` are quality 3, item level 60–65
    and bind on equip; `S038`–`S042` are quality 4, item level 68–83, bind on
    pickup and require Tailoring `197` at rank 300 to equip. Armor, fixed stat
    slots and the fire resistance of `S037` come from the workbook `Atributos`
    sheet; inherited models, durability and sell price come from each recipe's
    workbook model item, while inherited spells, item sets, affixes, random
    properties and class/race restrictions are not copied.
  - 8 profession bags (`S043`–`S050`): quality 2, bind on equip, required
    level 0, `class 1`, `InventoryType 18`, with the workbook slots and filter
    families:
    - Mining (`subclass 6`, `BagFamily 1024`): `S043` 12 slots, `S047` 16 slots;
    - Gem (`subclass 5`, `BagFamily 512`): `S044` 12 slots, `S048` 16 slots;
    - Engineering (`subclass 4`, `BagFamily 128`): `S045` 14 slots, `S049` 18 slots;
    - Inscription (`subclass 8`, `BagFamily 16`): `S046` 14 slots, `S050` 18 slots.
    Bags use the workbook technical-reference item metadata (display ID from the
    workbook) and are craftable, tradeable and sellable.
  - 9 permanent leg spellthreads (`S051`–`S059`): quality 2 tradeable
    consumables (`class 0`, `subclass 6`, `bonding=0`) applying permanent leg
    enchantments through the native permanent enchantment slot
    (`PERM_ENCHANTMENT_SLOT`, `SPELL_EFFECT_ENCHANT_ITEM`, effect `53`). One
    unit is consumed per application, only one permanent enhancement can be
    active per leg piece, and applying a new spellthread replaces the existing
    permanent leg enchantment (including Leatherworking leg reinforcements).
    Each use spell targets legs (`EquippedItemClass=4`,
    `EquippedItemSubclass=31`, `EquippedItemInvTypes=128`) and uses native
    `Spell.dbc` `BaseLevel` capped at the classic level-60 maximum; the item
    `RequiredLevel` enforces the minimum character level and
    `SpellItemEnchantment.MinLevel` gates the stat effect in
    `Player::ApplyEnchantment`. Spellthreads use multi-stat
    `SpellItemEnchantment` effects where the workbook requires two stats:
    `S051` +2 Spell Power (skill 90, level 15), `S052` +2 Stamina (115, 20),
    `S053` +4 Spell Power (155, 25), `S054` +3 Spirit and +2 Intellect (185,
    30), `S055` +7 Spell Power (215, 40), `S056` +5 Stamina (240, 45), `S057`
    +9 Spell Power (275, 50), `S058` +12 Spell Power and +4 Stamina (300, 60)
    and `S059` +9 Spell Power and +3 Mana per 5 sec (300, 60).
- **Acquisition:**
  - 41 recipes (`S001`–`S013`, `S015`–`S018`, `S020`–`S024`, `S026`–`S027`,
    `S029`–`S030`, `S043`–`S050` and `S051`–`S057`) are trainer recipes for
    the non-specialization Tailoring templates provided by Grimfeather
    `mod-individual-progression` (`data/sql/world/base/professions.sql`):
    `636` (Journeyman), `637` (Expert) and `638` (Artisan), generating 63
    `trainer_spell` rows with the classic Tailoring rank money costs. Recipes
    follow the module's cumulative tier structure: `636` teaches recipes with
    minimum skill <=75 (5 rows), `637` teaches <=150 (17 rows), and `638`
    teaches all 41 classic recipes up to skill 300. The Shadoweave
    specialization trainer template `108` is left untouched. Because the
    module deletes and recreates `trainer_spell` rows for `636`/`637`/`638`,
    reapply the Tailoring SQL after updating that module.
  - 18 recipes use bind-on-pickup/ordinary **pattern items** (`Patrón: …` in
    Spanish) with class `9`, subclass `2`, display ID `15274`, `spellid_1=483`
    (trigger `0`), `spellid_2=<recipe spell>` (trigger `6`),
    `RequiredSkill=197` and `RequiredSkillRank` equal to the recipe minimum
    skill:
    - 14 level-300 patterns (`S031`–`S042`, `S058`, `S059`) are bind-on-pickup
      (`bonding=1`) and sold with unlimited stock by the workbook's reputation
      vendors for 5 gold (`50000` copper; the workbook did not specify prices,
      so a uniform price inside the base rank 4–6 Tailoring pattern range was
      chosen, matching the Classic Jewelry design convention):
      - Argent Dawn (`529`): Friendly (`4`) `S031`, Honored (`5`) `S034`,
        Revered (`6`) `S042` sold by Quartermaster Miranda Breechlock
        (`11536`);
      - Cenarion Circle (`609`): Friendly (`4`) `S032`, Honored (`5`) `S059`,
        Revered (`6`) `S040`/`S041` sold by Aendel Windspear (`15293`);
      - Thorium Brotherhood (`59`): Friendly (`4`) `S033`, Honored (`5`)
        `S037`/`S058`, Revered (`6`) `S039` sold by Lokhtos Darkbargainer
        (`12944`);
      - Timbermaw Hold (`576`): Friendly (`4`) `S035`, Honored (`5`) `S036`
        sold by Meilosh (`11557`);
      - Zandalar Tribe (`270`): Honored (`5`) `S038` sold by Rin'wosho the
        Trader (`14921`).
    - 4 lower-level patterns (`S014`, `S019`, `S025`, `S028`) are ordinary
      tradeable patterns (`bonding=0`, matching classic Tailoring vendor
      patterns) with no reputation requirement, sold with unlimited stock by
      the existing Tailoring supplier in the workbook city:
      - Booty Bay: Cowardly Crosby (`2672`) sells `S014` for 10 silver
        (`1000` copper);
      - Gadgetzan: Vizzklick (`6568`) sells `S019` for 50 silver (`5000`);
      - Everlook: Qia (`11189`) sells `S025` for 1 gold 20 silver (`12000`);
      - Nighthaven/Moonglade: Darnall (`7940`) sells `S028` for 2 gold 20
        silver (`22000`).
    The 18 `npc_vendor` rows are the exact pattern-item × vendor product.
- **77 new item rows** (`92600`–`92676`): 59 crafted items (`92600`–`92658`)
  and 18 pattern items (`92659`–`92676`). No new crafting material item is
  added. ID assignment follows the `Snnn` design key: crafted item
  `92600 + (nnn - 1)`, recipe spell `90600 + (nnn - 1)`, SkillLineAbility
  `30600 + (nnn - 1)`; pattern items use `92659`–`92676` in `S`-key order,
  and spellthread use spells/enchantments use `90659`–`90667`/`4100`–`4108`
  in `S051`–`S059` order. (The workbook catalog is ordered by skill, not by
  `Snnn` key.)
- Adjusts **71 existing classic Tailoring recipes/items**:
  - 67 existing `item_template` rows receive absolute fixed-stat updates from
    the workbook `Atributos` sheet (38 stat-only entries plus 29 stat-and-cost
    entries). Existing names, item level, quality, models, binding,
    requirements, armor, resistances, item sets and spell effects are
    preserved (notably `7056` keeps its 7 fire resistance and `14103` keeps
    both resistances and its single effect `9398`).
  - 33 existing recipe `spell_dbc` rows receive their final reagent arrays
    from the `Costes` sheet (29 stat-and-cost rows plus 4 cost-only bag rows).
- **Skill-up cap (deliberate deviation from the workbook):** the workbook asks
  for thresholds above the classic 300 cap for recipes at skill 290+ and 300
  (`300/305/310` and `300/302/305`). To follow the repository learning and
  avoid awarding skill points at skill 300 when the profession cap is raised,
  all `SkillLineAbility` trivial thresholds are clamped to the classic cap:
  `TrivialSkillLineRankHigh = min(minimum + 30, 300)` and
  `TrivialSkillLineRankLow = min(minimum + 10, High - 1)`.
- **Deliberate deviation from the workbook (garment level gate):** the
  workbook requires both the minimum character level and a minimum garment
  item level. The native `SPELL_EFFECT_ENCHANT_ITEM` check compares
  `Spell.BaseLevel` with the target garment's `RequiredLevel` when non-zero
  (falling back to `ItemLevel` only when zero), so a true `ItemLevel` gate
  would require a spell script/module or core patch. Without a module, the
  implementation uses the native `RequiredLevel` gate with the workbook
  thresholds (`15`–`60`, all within the classic level-60 maximum). This is an
  accepted relaxation, matching the Classic Leatherworking contract.
- **Deliberate design decisions where the workbook was silent:** the four
  neutral-city patterns are bind-on-usable/no-bind tradeable patterns sold by
  the existing city Tailoring suppliers with prices derived from the base
  Tailoring pattern price scale; the 14 reputation patterns cost a uniform
  5 gold; and bag/thread vendor sell prices use explicit classic-tier values
  (bags 8 silver–1 gold by slot tier; spellthreads 2 silver–50 silver by
  threshold) instead of copying the much higher TBC reference-item prices.
  Pattern items reuse existing display ID `15274`.
- No module, core source patch, new client texture/model, boss recipe drop or
  temporary enhancement is included.

## Ownership and files

Paths are relative to the repository root unless explicitly noted.

| Layer | Files / paths | Responsibility |
|---|---|---|
| World SQL | `data/sql/custom/db_world/classic_tailoring_recipes.sql` | New crafted items, bags, spellthreads, pattern items, locales, item DBC overlay, recipe/use spells, SkillLineAbility, enchantment definitions, trainer rows and vendor rows |
| World SQL | `data/sql/custom/db_world/classic_tailoring_rebalance.sql` | 67 existing item fixed-stat updates and 33 existing recipe reagent updates |
| World manifest | `data/sql/custom/db_world/manifest.txt` | Registers both SQL files after Classic Leatherworking |
| DBC / client assets | `dbc/Item.dbc`, `dbc/Spell.dbc`, `dbc/SkillLineAbility.dbc`, `dbc/SpellItemEnchantment.dbc` | Tracked server/client DBC resources aligned with SQL overlays |
| Client patches | `client_patches/regular_client/patch-Z.mpq`, `client_patches/hd_client/patch-Z.mpq` | Carry updated `Item.dbc`, `SkillLineAbility.dbc` and `SpellItemEnchantment.dbc` |
| Client patches | `client_patches/patch-enUS-Z.mpq`, `client_patches/patch-esES-Z.mpq` | Carry the canonical bilingual `Spell.dbc` with 68 new rows and 33 modified recipe rows |
| Tooling | `scripts/agent/validate_profession_feature.py`, `scripts/agent/profession_specs/classic-tailoring-1-300.json`, `scripts/tests/test_profession_validator.py` | Adds reusable container/bag and multi-stat permanent-enhancement validation; Tailoring spec and regression test |
| Documentation | `docs/project/features/classic-tailoring-1-300.md`, `docs/project/CUSTOM-CONTENT.md`, `docs/project/components/custom-world-sql.md`, `docs/project/components/client-assets.md`, indexes, reference and learnings | Design, IDs, contracts and evidence |

## Identifier allocation

Follow [`../decisions/ADR-0008-custom-id-allocation-policy.md`](../decisions/ADR-0008-custom-id-allocation-policy.md).
Blocks are recorded in [`../CUSTOM-CONTENT.md`](../CUSTOM-CONTENT.md).

| Namespace | Block / IDs | Status | Evidence / contract |
|---|---|---|---|
| `item_template` / `Item.dbc` | reserved `92600`–`92699`; used `92600`–`92676` | active | 77 items: crafted `92600`–`92658`, patterns `92659`–`92676`; tracked DBC and root patches |
| `spell_dbc` / `Spell.dbc` | reserved `90600`–`90699`; used `90600`–`90667` | active | 59 recipe spells `90600`–`90658` and 9 spellthread use spells `90659`–`90667`; SQL overlay, tracked DBC and both locale patches |
| `skilllineability_dbc` / `SkillLineAbility.dbc` | reserved `30600`–`30699`; used `30600`–`30658` | active | 59 recipe rows (skill `197`) in SQL overlay, tracked DBC and root patches |
| `spellitemenchantment_dbc` / `SpellItemEnchantment.dbc` | reserved `4100`–`4199`; used `4100`–`4108` | active | 9 permanent leg spellthread enchantments in SQL overlay, tracked DBC and root patches |
| `npc_vendor` | existing vendors `2672`, `6568`, `11189`, `7940`, `11536`, `15293`, `12944`, `11557`, `14921`; patterns `92659`–`92676` | active | 18 new vendor rows; no new NPC IDs |

Collision checks: `item_template` `92600`–`92699` and `spell_dbc`
`90600`–`90699` returned no evidence in tracked SQL/DBC; `skilllineability_dbc`
`30600`–`30699` and `spellitemenchantment_dbc` `4100`–`4199` returned only
review mentions unrelated to those namespaces (`30647` as an item display/model
ID in Leatherworking and `4127`/`4180`/`4148` as display/coordinates in vendor
SQL). DEV/MySQL and module/upstream live checks remain pending because no DEV
database is reachable in this host.

## Database contract

- World SQL files and manifest positions: `classic_tailoring_recipes.sql`
  (item 31), `classic_tailoring_rebalance.sql` (item 32). Both follow Classic
  Leatherworking and have no ordering dependency on earlier custom SQL files.
- `classic_tailoring_recipes.sql` is transactional and idempotent for its owned
  ranges: it deletes only item IDs `92600`–`92676`, locale rows, item DBC
  overlay rows, new spell IDs `90600`–`90667`, SkillLineAbility rows,
  `spellitemenchantment_dbc` rows `4100`–`4108`, trainer rows for trainers
  `636`/`637`/`638` in `90600`–`90658` and its 18 vendor rows before recreating
  them.
- Required base tables/data: `item_template`, `item_template_locale`,
  `item_dbc`, `spell_dbc`, `skilllineability_dbc`, `spellitemenchantment_dbc`,
  `trainer_spell`, `npc_vendor`, Tailoring skill line `197`, module trainer
  templates `636`/`637`/`638` from `mod-individual-progression`
  (`data/sql/world/base/professions.sql`), existing vendor IDs above, base
  material item IDs and base model/bag/thread reference items. Trainer money
  costs follow the base classic Tailoring rank costs. The module maps the
  Stormwind instructor Lawrence Schneider (`1300`) to `636`; no DEV database
  is available in this host.
- Recipes use spell effect `24` (`SPELL_EFFECT_CREATE_ITEM`) with
  `EffectItemType_1` pointing to the crafted item. SkillLineAbility uses
  `MinSkillLineRank = minimum skill`, `AcquireMethod = 0`, and the clamped
  workbook thresholds `TrivialSkillLineRankHigh = min(minimum + 30, 300)`,
  `TrivialSkillLineRankLow = min(minimum + 10, High - 1)`.
- Bags use `class=1`, `InventoryType=18`, explicit `ContainerSlots`,
  `BagFamily` and subclass (mining `1024/6`, gems `512/5`, engineering `128/4`,
  inscription `16/8`), required level `0`, bind on equip and
  `DisenchantID=0`/`RequiredDisenchantSkill=-1`.
- Permanent spellthreads use item use spells with `Effect_1 = 53`
  (`SPELL_EFFECT_ENCHANT_ITEM`), `EquippedItemClass=4`,
  `EquippedItemSubclass=31`, `EquippedItemInvTypes=128` (legs), and
  `EffectMiscValue_1` pointing to the matching `spellitemenchantment_dbc` row
  (`Effect_1/2 = 5`, stat `EffectArg_i` = 5/6/7/43/45 and points min/max for
  each active stat, `Flags=1` `ENCHANTMENT_CAN_SOULBOUND`, `MinLevel` equal to
  item required level). Use spells carry the native `BaseLevel` garment check
  (`15/20/25/30/40/45/50/60/60` capped at 60); true item-level gating is not
  implemented, as documented above.
- `classic_tailoring_rebalance.sql` applies absolute idempotent updates to 67
  existing `item_template` rows (all 10 fixed-stat type/value pairs only; no
  armor, resistance, level or effect changes) and inserts/updates 33 existing
  recipe `spell_dbc` rows (reagent columns only). Existing item names, item
  levels, quality, models, binding, armor, resistances, item sets and spell
  effects are preserved.
- No character-database migration, module or core patch is needed beyond
  normal world SQL application and DBC/client deployment.
- **Rollback/removal**: delete the owned new ranges (`item_template`
  `92600`–`92676`, locale, `item_dbc`, `spell_dbc` `90600`–`90667`,
  `skilllineability_dbc` `30600`–`30658`, `spellitemenchantment_dbc`
  `4100`–`4108`, trainer/vendor rows), restore tracked DBC files and patch
  archives from the previous revision, and **restore the 67 affected
  `item_template` rows and 33 affected `spell_dbc` rows from backup or inverse
  SQL** (`classic_tailoring_rebalance.sql` is not reverted by deleting new IDs).
  Preserve item armor, resistances, item sets and spell effects when restoring.
  The golden rollback source is the pre-change base rows backup or an inverse
  SQL update for each target ID.
- Profession spec:
  `scripts/agent/profession_specs/classic-tailoring-1-300.json`, validated with
  `scripts/agent/validate_profession_feature.py --spec <spec>`.

## DBC and client contract

| Asset / DBC | Records / rows | Server / client requirement | Evidence or deployment status |
|---|---|---|---|
| `Item.dbc` | 77 new rows `92600`–`92676` | Required on server and both root client patches | Present in tracked `dbc/Item.dbc` and both root patches; deployment unverified |
| `Spell.dbc` | 68 new rows `90600`–`90667`; 33 existing recipe rows with updated reagents | Required on server and client | Present in tracked bilingual `dbc/Spell.dbc` and both byte-identical locale patches; deployment unverified |
| `SkillLineAbility.dbc` | 59 new rows `30600`–`30658` (Tailoring `197`) | Required on server and both root client patches | Present in tracked DBC and both root patches; deployment unverified |
| `SpellItemEnchantment.dbc` | 9 new rows `4100`–`4108` | Required on server and both root client patches | Present in tracked DBC and both root patches; deployment unverified |
| `spellitemenchantment_dbc` SQL overlay | 9 rows `4100`–`4108` | Server world-table overlay matching the DBC | Present in `classic_tailoring_recipes.sql`; live application pending |

- Locale coverage: `item_template_locale` esES rows for all 77 new items;
  pattern names use `Patrón: <nombre>` and descriptions
  `Te enseña a crear <nombre>.`; `Spell.dbc` enUS/esES names and descriptions
  for all new recipe/use spells (including native garment requirement and
  soulbound note on spellthread use spells); `SpellItemEnchantment.dbc`
  enUS/esES names for all 9 spellthreads. New Spell rows write Spanish only to
  the real client slot `+6` (`142`/`159`/`176`/`193`) and the SQL overlay
  duplicates Spanish into the positional slot and the `*_Lang_esES` column
  (`+9`). Existing `SpellItemEnchantment` base rows keep both enUS and esES
  names.
- Visual/UI assets: new crafted items reuse existing display IDs from the
  workbook; new pattern items reuse existing pattern icon display ID `15274`;
  no new textures or models are added.
- Human deployment remains required for applying SQL to `acore_world`,
  synchronizing server `bin/dbc` files (including `SpellItemEnchantment.dbc`)
  and distributing the four client patch archives; static repository checks
  cannot prove an installed server/client copy.

## Validation

Performed in this repository checkout:

- [x] ID collision checks with `python3 scripts/agent/check_custom_id.py`
  (`suggest`/`check` for `92600`–`92699`, `90600`–`90699`, `30600`–`30699`,
  `4100`–`4199`); only unrelated textual review mentions were found, and
  reserved blocks were recorded in `CUSTOM-CONTENT.md`. DEV/MySQL and upstream
  live checks remain pending because no DEV database is reachable in this
  host.
- [x] `python3 -m unittest discover -s scripts/tests -v` passed (42 tests,
  including the Tailoring spec regression, trainer-set negative test and
  container/spellthread validator negative test).
- [x] `bash scripts/apply-db-world.sh --validate` passed (via Git Bash with an
  LF-normalized manifest copy in this Windows checkout) with both new SQL
  files registered in `manifest.txt`.
- [x] Workbook cross-check against the generated SQL/DBC: 59 recipes, 77 items
  (59 crafted + 18 patterns), 77 locales, 77 item DBC rows, 68 new spells,
  59 SkillLineAbility rows, 9 enchantments, 63 trainer rows, 18 vendor rows,
  67 existing item updates and 33 recipe reagent updates; all recipe reagents
  contiguous/unique; all bag fields match workbook slots/families; all
  spellthread effects and levels match workbook; all 67 item updates use only
  stat columns; all 33 recipe updates use only reagent columns; SLA thresholds
  clamped at 300.
- [x] DBC round-trip checks: record counts, headers, string blocks, unchanged
  row preservation and expected new/modified IDs in `Item.dbc`, `Spell.dbc`,
  `SkillLineAbility.dbc` and `SpellItemEnchantment.dbc`; localized new strings
  verified in real 3.3.5a DBC slots (`enUS`/`esES`) and SQL overlays verified
  at positional and labeled esES columns.
- [x] Client patch member checks: all replaced members decompress to the
  tracked DBC bytes, unchanged members and hash placements are preserved, both
  locale patches remain byte-identical, and standard MPQ lookup starting from
  `TABLE_OFFSET` resolves every member including `(listfile)`.
- [x] `python3 scripts/agent/validate_profession_feature.py --spec
  scripts/agent/profession_specs/classic-tailoring-1-300.json` passed
  (ranges/counts, recipes/items, reagents, trainers/SLA, classic skill cap,
  bag container contract, skill-required epics, spellthread enchantment
  effects/levels, vendor rows, disenchant tiers, locale slots, SQL overlays,
  existing-update scope and rollback docs, client patch parity).
- [x] `python3 scripts/mpq_tool.py validate` passed for all four client patch
  archives and `compare --byte-identical --fail-on-diff` passed for the locale
  pair.

Pending human/live checks:

- [ ] Apply the world SQL manifest to `acore_world` twice and inspect rows and
  `worldserver` logs.
- [ ] Deploy updated server DBC files to `env/dist/bin/dbc` (including
  `SpellItemEnchantment.dbc`) and test both regular and HD clients with
  `enUS`/`esES` patches.
- [ ] Confirm the installed `mod-individual-progression` trainer templates
  `636`/`637`/`638` are present and visible with the 5/17/41 recipe rows;
  reapply `classic_tailoring_recipes.sql` if the module's `professions.sql`
  is run again, because it recreates all `trainer_spell` rows for those
  templates. Specialization template `108` is intentionally excluded.
- [ ] In-game acceptance matrix: trainer learning costs/skill-ups for the 41
  trainer recipes at templates `636`/`637`/`638`, including no skill-up at skill
  300; neutral city vendor patterns (`2672`, `6568`, `11189`, `7940`) and
  reputation vendors (`11536`, `15293`, `12944`, `11557`, `14921`) including
  reputation/price/stock; pattern learning; all material consumption; crafted
  item stats, required levels and icon/locales; epic `S038`–`S042` Tailoring
  `197` rank 300 requirement; all 8 bag filters (`BagFamily`) with bank,
  logout and bag-swap checks; all 9 spellthreads' stat tooltips, single-unit
  consumption, user-level gating, garment-level native gate, replacement of
  existing permanent leg enchantments (including Leatherworking
  reinforcements), soulbinding via `Flags=1` and persistence across reconnect;
  disenchant behavior of crafted equipment.
- [ ] Workbook operational checks that cannot be verified from this repository:
  review AHBot auctions, dungeon currency vendors and Playerbots equipment
  generation to exclude patterns and band materials from automatic
  generation/sale while allowing player sales; verify the classic Naxxramas
  Frozen Rune (`22682`) acquisition route and wall-rune access before
  publishing `S042` (avoid level-80 Naxxramas dependency); verify special
  teaching checks for existing iconic recipes if desired.

## Deployment and update notes

- Required deployment order: apply the world manifest (or the two new SQL files
  in listed order) while the server is stopped; deploy tracked DBC files to
  the server DBC directory; distribute `patch-Z.mpq` (regular or HD) plus the
  matching locale patch (`patch-enUS-Z.mpq` or `patch-esES-Z.mpq`); start the
  worldserver.
- Dependencies likely to drift: base `Item.dbc`/`Spell.dbc`/`SkillLineAbility.dbc`/
  `SpellItemEnchantment.dbc`, `mod-individual-progression` trainer templates
  `636`/`637`/`638` and their classic rank costs, vendor IDs and base material
  IDs, and existing `spell_dbc` overlay behavior. Re-check generated rows after
  upstream/client/module baseline updates.
- Removal/rollback: delete owned new rows/blocks, restore tracked DBC and
  patch archives from the previous revision, and restore the 67 affected base
  `item_template` rows plus the 33 modified `spell_dbc` rows from backup or
  inverse SQL. No module or core source patch is involved.
- Evidence labels: repository assets are TRACKED/static-validated; live
  database, client patch installation and in-game behavior remain UNKNOWN
  pending human validation.

## Limitations / debt

- **Module trainer dependency:** trainer rows target
  `mod-individual-progression` templates `636`/`637`/`638` (created by its
  `professions.sql`). Re-running that module SQL overwrites `trainer_spell` for
  those templates; reapply `classic_tailoring_recipes.sql` after module
  updates. The stock AzerothCore templates `72`/`73`/`74` are not targeted.
- The native effect `53` garment check compares `Spell.BaseLevel` with the
  target item's `RequiredLevel` when non-zero (falling back to `ItemLevel` when
  zero). Because no module/core patch is used, the workbook's garment
  `ItemLevel` minimum is relaxed to these native thresholds (`15`–`60`; true
  item-level gating is intentionally not implemented).
- Workbook prices were omitted for new patterns, bags and spellthreads; the
  explicit price choices above are documented design decisions, not workbook
  values.
- Existing deployment gaps `DEBT-004` and `DEBT-007` still apply to server DBC
  and client patch parity; see [`../debt/REGISTER.md`](../debt/REGISTER.md).

## References

- [`../CUSTOM-CONTENT.md`](../CUSTOM-CONTENT.md)
- [`../reference/profession-recipe-contract.md`](../reference/profession-recipe-contract.md)
- [`../components/custom-world-sql.md`](../components/custom-world-sql.md)
- [`../components/client-assets.md`](../components/client-assets.md)
- [`data/sql/custom/db_world/classic_tailoring_recipes.sql`](../../../data/sql/custom/db_world/classic_tailoring_recipes.sql)
- [`data/sql/custom/db_world/classic_tailoring_rebalance.sql`](../../../data/sql/custom/db_world/classic_tailoring_rebalance.sql)
