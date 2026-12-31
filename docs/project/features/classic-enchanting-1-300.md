# Classic Enchanting 1–300

Status: implemented in the control repository. World SQL, tracked DBC files,
client patch archives, tooling and documentation are updated; live database
application, server/client DBC deployment and in-game behavior remain human
deployment steps.

## Design contract

- Adds **48 new Enchanting recipes** (`N01`–`N48`) for skill 1–300 and
  character/target item level 5–60, with Spanish names from the source workbook
  and authored English names/descriptions. Every new recipe is a native
  permanent enchantment spell (`Effect_1 = 53`) targeting a new
  `SpellItemEnchantment` row and creating a new tradeable scroll item on vellum
  through `EffectItemType_1`.
  - `N01`–`N30` are trainer recipes taught by the non-specialization Enchanting
    templates from `mod-individual-progression`
    (`data/sql/world/base/professions.sql`): **621** (<=75: 6 recipes),
    **622** (<=150: 13 recipes) and **623** (all 30 new trainer recipes up to
    skill 290). Prices follow the workbook brackets: 1 silver (<=75), 5 silver
    (<=150), 20 silver (<=225) and 75 silver (226–300). That module deletes and
    recreates `trainer_spell` for `621`/`622`/`623`; reapply this feature's SQL
    after updating the module.
  - `N31`–`N48` are level-60 **formula items** (`Fórmula: …` in Spanish, class
    `9`, subclass `8`, display `7798`, `RequiredSkill=333`, rank from the
    catalog). Formula items are visible to every player (`Flags=64`, without
    `HIDE_UNUSABLE_RECIPE`). Vendor formulas are BoP (`bonding=1`) with
    reputation and price on both item and `npc_vendor`; boss-drop formulas are
    unbound (`bonding=0`) with zero reputation/price. **Drop formulas carry no
    profession `conditions`**, so any player can see and loot them and trade
    them until learned, as required by the workbook's economy rules. One shared
    roll per kill, maximum one copy.
    - **6 vendor formulas:** `N31` Miranda Breechlock (`11536`, Argent Dawn
      `529`, Honored `5`, 5 g); `N32` Kania (`15419`, Cenarion Circle `609`,
      Revered `6`, 8 g); `N33` Lokhtos Darkbargainer (`12944`, Thorium
      Brotherhood `59`, Honored `5`, 6 g); `N34` Meilosh (`11557`, Timbermaw
      Hold `576`, Revered `6`, 8 g); `N35` Rin'wosho the Trader (`14921`,
      Zandalar Tribe `270`, Honored `5`, 8 g); `N36` Kania (`15419`, Cenarion
      Circle `609`, Revered `6`, 10 g).
    - **12 boss-drop formulas (all 30%, the project 30–50% boss recipe drop
      floor):** `N37` Hydrospawn (`13280`) 30%, `N38` Balnazzar (`10813`) 30%,
      `N39` General Drakkisath (`10363`) 30%, `N40` Prince Tortheldrin
      (`11486`) 30%, `N41` Instructor Malicia (`10505`) 30%, `N42` Darkmaster
      Gandling (`1853`) 30%, `N43` Lucifron (`12118`) 30%, `N44` Ragnaros
      (`11502`) 30%, `N45` Nefarian (`11583`) 30%, `N46` Vaelastrasz (`13020`)
      30%, `N47` Hakkar (`14834`) 30% and `N48` Prophet Skeram (`15263`) 30%.
      Lower workbook chances were raised to the 30% project floor.
- **Adds 48 scroll items** (`92900`–`92947`, one per new recipe): class `0`,
  subclass `6`, display `811`, stack `5`, tradeable (`bonding=0`),
  `RequiredSkill=0` so any customer can use them, `spellid_1` = recipe spell,
  `Flags=0x10000000|0x40` copied from native 3.3.5a scrolls. Direct trade
  enchanting and vellum-crafted scrolls stay native. Creating scrolls needs a
  vellum whose item level passes `BaseLevel` (Vellum III `43145`/`43146` for
  the level-55/60-gated recipes).
- **Level and weapon target rules:** all new and adjusted spells set native
  `BaseLevel` so the target item's `RequiredLevel` (or `ItemLevel` when
  `RequiredLevel=0`) must meet the catalog level. For level-60 recipes
  (`N31`–`N48`, the 11 recovered recipes and `20035`/`20036`/`22750`) the core
  approximation uses `BaseLevel=55` to honor the workbook's
  `RequiredLevel ≥ 55` allowance; the further `ilvl ≥ 60` and caster-level-60
  clauses cannot be expressed by native data without a script and remain a
  documented relaxation. Item-level-0/quest items still follow the native
  `ItemLevel` fallback. Slot masks restrict armor/weapon targets:
  bracers/chest/cloak/gloves/boots use all armor subclasses (`31`) with the
  matching inventory types, shields `64`, main-hand melee weapons mask
  `189939` (all melee one/two-hand, excluding ranged/wands) and 2H weapons mask
  `1378`. `EffectMiscValueB_1` follows the native armor/weapon convention
  (`14` armor, `15` weapon). New recipes set the rod category
  `RequiredTotemCategoryID_1` from the workbook's skill thresholds: Runed
  Copper Rod `6` (skill 1–99), Runed Silver Rod `7` (100–149), Runed Golden
  Rod `8` (150–199), Runed Truesilver Rod `9` (200–289) and Runed Arcanite
  Rod `10` (290–300); existing adjusted classic recipes keep their native rod
  requirements. Native data cannot enforce "main hand only" for one-hand
  weapons nor prevent dual-wielded 2H Fury bonuses; those remain documented
  limitations.
- **School spell power:** generic spell power uses `ItemModType` `45`.
  Fire/Frost/Shadow gloves reuse existing equip-aura spells `25065`/`25066`/
  `25064` through `Effect_1=3`; Arcane/Nature/Holy use three new hidden equip
  aura spells `91148`–`91150` (same `SPELL_AURA_MOD_DAMAGE_DONE` school-mask
  pattern as `25065`, +20) because 3.3.5a has no per-school item stat modifier.
  These school enchantments only modify damage of that school and do not boost
  healing; generic healing/spell power keeps using stat `45`.
- **Recovery access for 11 classic skill-300 formulas:** existing recipes
  `C25086` Dodge, `C25081` Greater Fire Resistance, `C25082` Greater Nature
  Resistance, `C25083` Stealth, `C25084` Subtlety, `C25078` Fire Power, `C25074`
  Frost Power, `C25079` Healing Power, `C25073` Shadow Power, `C25080` Superior
  Agility and `C25072` Threat receive new custom formula items `92966`–`92976`
  (in that workbook order) teaching the existing base spell IDs. Existing base
  formula items and routes are preserved untouched. Vendor recovery formulas
  are BoP and use `Flags=64`; drop recovery formulas are unbound (`bonding=0`)
  and use `Flags=64` without `conditions`. New sources:
  - Vendors (BoP, Revered `6`, 10 g): `C25081`/`C25072` Lokhtos (`12944`);
    `C25082` Kania (`15419`); `C25083` Meilosh (`11557`); `C25079` Miranda
    (`11536`); `C25080` Rin'wosho (`14921`).
  - Drops (unbound, no conditions, normalized to the 30% project floor):
    `C25086` Drakkisath (`10363`) 30%; `C25084` Malicia (`10505`) 30%;
    `C25078` Lucifron (`12118`) 30%; `C25074` Hydrospawn (`13280`) 30%;
    `C25073` Gandling (`1853`) 30%.
  - All 11 adjusted recovered spells receive the workbook's vanilla reagent
    arrays and the level-60/55 approximation described above.
- **Adjusts 40 existing classic recipes** (`C` rows in the workbook; includes
  the 11 recovered spells):
  - All 40 recipe spells receive final reagent arrays; 14 effect-changing
    recipes get a **private `SpellItemEnchantment` clone** (`4348`–`4361`) and
    repointed `EffectMiscValue_1`, leaving shared base enchantment rows
    (`7771`, `7857`, `7863`, `13421`, `13485`, `13607`, `13663`, `13858`,
    `13917`, `20015`, `20028`, `20035`, `20036`, `22750`) untouched for any
    other consumer.
  - 15 existing spells receive updated English/Spanish descriptions (the 14
    changed effects plus `C25086`, replacing its stale level-35 restriction
    text with level 55); the absolute `UPDATE`s write Spanish to both the real
    positional `+6` column (`Description_Lang_zhCN` in the schema label order)
    and the labeled `Description_Lang_esES` `+9` column. All 40 spells set
    `BaseLevel` to the catalog level (`55` for the 14 level-60 exceptions) so
    the new target-item floor also applies to new applications while already
    enchanted items are preserved.
  - All 40 existing `SkillLineAbility` rows set `MinSkillLineRank` to the
    workbook skill (preserving their classic `TrivialSkillLineRankHigh/Low`
    curves and acquisition method). Existing module `trainer_spell` rows
    already use those catalog skill ranks for classic trainer-taught recipes,
    so no `trainer_spell` update is required.
- **Recipe skill thresholds and learning curve:** new SLA rows use
  `MinSkillLineRank = H`, `TrivialSkillLineRankLow = min(H+15, High-1)` and
  `TrivialSkillLineRankHigh = min(H+45, 300)`, implementing the workbook's
  yellow H+15 / green ≈H+30 / grey H+45 curve with the classic 300 cap
  clamped. New recipes remain permanent, one-enchantment-per-item native
  behavior; vellum scrolls cost the base Enchanting Vellum separately.
- **No new crafting materials, NPCs, GO spawns, modules or core source patches
  are added.** The three hidden spell power auras are server/client spell rows
  only.

### Leveling mastery recipes implemented

The profession also owns two leveling mastery tiers with **quality-4 BoP crafted items** (no `RequiredSkill` to equip), **BoP quest-reward patterns** (`Flags=64`, `bonding=1`), **BoP class-12 quest items** (`maxcount=1`, `SellPrice=0`) and 100% boss drops. The seven professions share the reusable mastery contract; this profession keeps its two mastery recipes and no new crafting material is introduced.

| Tier | Level / skill / iLvl | Crafted item | Pattern reward | Quest item | Boss and dungeon | Recipe / SLA |
|---|---|---|---|---|---|---|
| `T1` | 30 / 150 / 40 | `93136` Master's Weapon Oil / Aceite de Arma del Maestro | `93138` Formula: Master's Weapon Oil / Fórmula: Aceite de Arma del Maestro | `93140` Amnennar's Frost Shard / Esquirla de Escarcha de Amnennar | `7358` Amnennar the Coldbringer in Razorfen Downs (100%) | `91223` / `31012` |
| `T2` | 45 / 225 / 58 | `93137` Scroll of the Consecrated Weapon / Pergamino de Arma Consagrada | `93139` Formula: Scroll of the Consecrated Weapon / Fórmula: Pergamino de Arma Consagrada | `93141` Celebras's Arcane Essence / Esencia Arcana de Celebras | `12225` Celebras the Cursed in Maraudon (100%) | `91224` / `31013` |

`NM01` is a one-hour temporary weapon oil (`Effect_1=54`, `SpellItemEnchantment` `4400`, all weapon subclasses): +10 spell power, +15 attack power and +6 Agility. `NM02` is a permanent weapon scroll (`Effect_1=53`, `SpellItemEnchantment` `4401`, `Flags=1` `ENCHANTMENT_CAN_SOULBOUND`, all weapon subclasses): +12 spell power, +18 attack power and +8 Agility, binding the target weapon. Both are BoP quality-4 crafted items, not direct Enchanting spellbook recipes: their crafting recipes use `Effect_1=24` create-item.

- **Master NPC:** `90506` Enchantress Selune / Encantadora Selune (Master Enchanter / Maestra encantadora), fixed spawn GUID `900106` on map `0` at `(254.0, -1467.5, 55.45)`, orientation `4.5`, display ID `15505`, neutral faction `35`, `npcflag=2`, `unit_flags=2`, `AI=PassiveAI`; row in `creature_template`, `creature_template_model`, `creature_template_locale` (esES) and `creature`.
- **Quest chain (`quest_template` / `quest_template_addon`):** breadcrumb `91118` offers at capital trainers `1317`, `3345` and ends at the master; tier trials `91119` and `91120` start and end at the master. `MinLevel`/`RequiredSkillID`/`RequiredSkillPoints` are `30/`333`/150` for breadcrumb and T1 and `45/`333`/225` for T2 (`PrevQuestID` chain breadcrumb → T1 → T2). Trials reward the tier pattern via `RewardItem1` and require the tier quest item via `RequiredItemId1`; all quests have English `quest_template` text and esES `quest_template_locale`, `quest_request_items_locale` and `quest_offer_reward_locale` text.
- **Quest titles:** `91118` The Enchanter's Tower / La torre del encantador; `91119` The Frost Shard / La esquirla de escarcha; `91120` The Echo of Celebras / El eco de Celebras. The rebalance SQL sets the two capital trainer `creature_template.npcflag` rows to the absolute value `83` (gossip 1 + questgiver 2 + trainer 16 + profession trainer 64); `creature_queststarter` and `creature_questender` carry the exact relations.
- **Loot and DBC rows:** `creature_loot_template` rows `(7358, 93140)` and `(12225, 93141)` use `Chance=100`, `MinCount=1`, `MaxCount=1`, `Reference=0`, `QuestRequired=0`, `LootMode=1` and `GroupId=0`. `Item.dbc` receives `93136`–`93141`, `Spell.dbc` receives `91223`–`91226`, `SkillLineAbility.dbc` receives `31012`–`31013`, and `SpellItemEnchantment.dbc` receives `4400`–`4401`; the SQL file contains matching `item_dbc`, `spell_dbc` and `skilllineability_dbc` overlays, and the four client MPQs are updated from the tracked DBCs.
- **Crafting reagents:** T1 uses `11083`×3, `11082`×1; T2 uses `11137`×4, `11174`×2. All reagent IDs are existing base items; no new crafting material item is created.

## Ownership and files

Paths are relative to the repository root unless explicitly noted.

| Layer | Files / paths | Responsibility |
|---|---|---|
| World SQL | `data/sql/custom/db_world/classic_enchanting_recipes.sql` | 77 new items (48 scrolls + 29 formulas), locales, item DBC overlay, 51 new spells (48 recipes + 3 school auras), 62 enchantment rows (48 recipes + 14 clones), 48 SLA rows, 49 trainer rows, 12 vendor rows and 17 boss drop rows |
| World SQL | `data/sql/custom/db_world/classic_enchanting_rebalance.sql` | 40 existing `spell_dbc` overlay rows/updates (reagents, BaseLevel, 14 clone repoints, 15 descriptions) and 40 existing `skilllineability_dbc` minimum-rank updates |
| World manifest | `data/sql/custom/db_world/manifest.txt` | Registers both SQL files after Classic Engineering |
| DBC / client assets | `dbc/Item.dbc`, `dbc/Spell.dbc`, `dbc/SkillLineAbility.dbc`, `dbc/SpellItemEnchantment.dbc` | Tracked server/client DBC resources aligned with SQL overlays |
| Client patches | `client_patches/regular_client/patch-Z.mpq`, `client_patches/hd_client/patch-Z.mpq` | Carry updated `Item.dbc`, `SkillLineAbility.dbc` and `SpellItemEnchantment.dbc` |
| Client patches | `client_patches/patch-enUS-Z.mpq`, `client_patches/patch-esES-Z.mpq` | Carry the canonical bilingual `Spell.dbc`; byte-identical |
| Tooling | `scripts/agent/profession_specs/classic-enchanting-1-300.json`, `scripts/agent/validate_profession_feature.py`, `scripts/tests/test_profession_validator.py` | Enchanting spec and reusable validator support for effect-53 recipes, scroll items, auxiliary spells, formula targets, existing enchantment clones and localized existing-update columns |
| Documentation | `docs/project/features/classic-enchanting-1-300.md`, `docs/project/CUSTOM-CONTENT.md`, `docs/project/components/custom-world-sql.md`, `docs/project/components/client-assets.md`, `docs/project/reference/profession-recipe-contract.md`, `docs/project/LEARNINGS.md`, indexes | Design, IDs, contracts and evidence |

## Identifier allocation

Follow [`../decisions/ADR-0008-custom-id-allocation-policy.md`](../decisions/ADR-0008-custom-id-allocation-policy.md).
Blocks are recorded in [`../CUSTOM-CONTENT.md`](../CUSTOM-CONTENT.md).

| Namespace | Block / IDs | Status | Evidence / contract |
|---|---|---|---|
| `item_template` / `Item.dbc` | reserved `92900`–`92999`; used `92900`–`92976` plus mastery `93136`–`93141` | active | 83 items: 48 scrolls `92900`–`92947` (`N01`–`N48`), 29 formulas `92948`–`92976`, mastery oil/scroll `93136`–`93137`, formulas `93138`–`93139` and quest items `93140`–`93141` |
| `spell_dbc` / `Spell.dbc` | reserved `91100`–`91199`; used `91100`–`91150` plus mastery block `91223`–`91226` | active | 55 rows: 48 recipe spells `91100`–`91147`, 3 hidden school auras `91148`–`91150`, mastery crafting recipes `91223`–`91224` and oil/scroll use spells `91225`–`91226` |
| `skilllineability_dbc` / `SkillLineAbility.dbc` | reserved `30900`–`30999`; used `30900`–`30947` plus mastery `31012`–`31013` | active | 50 recipe rows (skill `333`) |
| `spellitemenchantment_dbc` / `SpellItemEnchantment.dbc` | reserved `4300`–`4399` plus mastery `4400`–`4401` | active | 64 rows: 48 new recipe enchantments `4300`–`4347`, 14 private clones `4348`–`4361`, mastery weapon oil `4400` and permanent weapon scroll `4401` |
| `npc_vendor` | existing vendors `11536`, `11557`, `12944`, `14921`, `15419`; formulas `92948`–`92953`, `92966`–`92976` | active | 12 new vendor rows; no new NPC IDs |
| `creature_loot_template` | bosses `1853`, `10363`, `10505`, `10813`, `11486`, `11502`, `11583`, `12118`, `13020`, `13280`, `14834`, `15263`; formulas `92954`–`92965`, `92966`–`92976` subset | active | 17 new formula drop rows; no new creature IDs |
| `conditions` | none | active | New and recovery formula drops carry no loot conditions; all formula items are visible to every player |

ID mapping:

- `N01`–`N48` by key number `nn`: recipe spell `91100 + nn - 1`, scroll item
  `92900 + nn - 1`, new enchantment `4300 + nn - 1`, SLA `30900 + nn - 1`.
- `N31`–`N48` formula item `92948 + nn - 31`.
- Recovery formulas `C25086` → `92966`, `C25081` → `92967`, `C25082` →
  `92968`, `C25083` → `92969`, `C25084` → `92970`, `C25078` → `92971`,
  `C25074` → `92972`, `C25079` → `92973`, `C25073` → `92974`, `C25080` →
  `92975`, `C25072` → `92976`.
- Existing effect clones `4348`–`4361` in workbook order: `C7771`, `C7857`,
  `C7863`, `C13421`, `C13485`, `C13607`, `C13663`, `C13858`, `C13917`,
  `C20015`, `C20028`, `C20035`, `C20036`, `C22750`.
- Hidden auras: `91148` Arcane, `91149` Nature, `91150` Holy.

Collision checks: `check_custom_id.py suggest/check` returned candidate blocks
`item_template` `92900`–`92999`, `spell_dbc` `91100`–`91199`,
`skilllineability_dbc` `30900`–`30999` and `spellitemenchantment_dbc`
`4300`–`4399` with no pre-existing tracked evidence before implementation; the
raw SQL mentions for `4300`–`4399` are item/reagent values in unrelated
namespaces and were inspected as non-colliding. Live DEV/MySQL and module
checks remain pending because no DEV database is reachable in this host.

## Database contract

- World SQL files and manifest positions: `classic_enchanting_recipes.sql`
  (item 37), `classic_enchanting_rebalance.sql` (item 38), both after Classic
  Engineering.
- `classic_enchanting_recipes.sql` is transactional and idempotent for its
  owned data: it deletes only item range `92900`–`92976`, locales, item DBC
  overlay rows, spell range `91100`–`91150`, SLA range `30900`–`30947`,
  enchantment range `4300`–`4361`, trainer rows for `621`/`622`/`623` in
  `91100`–`91129`, its 12 vendor rows and its 17 creature loot rows before
  recreating them. It performs no `DELETE` of base rows.
- Required base tables/data: `item_template`, `item_template_locale`,
  `item_dbc`, `spell_dbc`, `skilllineability_dbc`,
  `spellitemenchantment_dbc`, `trainer_spell`, `npc_vendor`,
  `creature_loot_template`; Enchanting skill line `333`; module trainer
  templates `621`/`622`/`623` from `mod-individual-progression`; base
  materials and vendor/boss IDs above; base spells `7457` (new spell clone
  source), `25064`–`25066` (shared school power auras) and the 40 adjusted
  classic spell IDs.
- `classic_enchanting_rebalance.sql` applies absolute idempotent updates:
  - 40 existing `spell_dbc` full overlay `INSERT IGNORE` rows + `UPDATE`s
    (reagent arrays, `BaseLevel`, `EffectMiscValue_1` on 14 clones,
    `Description_Lang_enUS` plus paired `Description_Lang_zhCN` positional
    `+6` and `Description_Lang_esES` labeled `+9` on 15 spells);
  - 40 existing `skilllineability_dbc` full overlay `INSERT IGNORE` rows +
    `UPDATE` of `MinSkillLineRank`.
  - No base `item_template` rows and no existing base `trainer_spell` rows are
    mutated by the rebalance SQL.
- **Rollback/removal:** delete the owned new rows/blocks listed above, restore
  tracked DBC and patch archives from the previous revision, and **restore the
  40 affected `spell_dbc` rows and 40 affected `skilllineability_dbc` rows from
  backup or inverse SQL** (or remove their overlay rows / restore base DBC
  rows and tracked DBC files). Deleting new IDs alone is insufficient because
  the 40 adjusted classic enchantments and 40 SLA rows remain changed; the
  golden rollback source is the pre-change base DBC/overlay rows backup or
  inverse SQL for each affected ID. Mastery additionally affects 2
  `creature_template` trainer rows (`1317`/`3345` `npcflag` 83/83), whether
  applying the tracked base values or rolling back the questgiver flags. No base enchantment rows are mutated
  (changed effects use new clone IDs `4348`–`4361`).
- AH Bot Plus operational rule: keep the new formula/scroll items
  (`92900`–`92976`) and raid-sourced materials out of artificial AHBot
  generation through the runtime `mod_ahbot.conf` exclusion/filter settings
  (the module configuration is deployment state outside this repository).
- Profession spec: `scripts/agent/profession_specs/classic-enchanting-1-300.json`,
  validated with `scripts/agent/validate_profession_feature.py --spec <spec>`.

## DBC and client contract

| Asset / DBC | Records / rows | Server / client requirement | Evidence or deployment status |
|---|---|---|---|
| `Item.dbc` | 83 new rows `92900`–`92976` and `93136`–`93141` | Required on server and both root client patches | Present in tracked `dbc/Item.dbc` and both root patches; deployment unverified |
| `Spell.dbc` | 55 new rows `91100`–`91150` and `91223`–`91226`; 40 existing rows receive reagent/`BaseLevel`/clone/description updates | Required on server and client | Present in tracked bilingual `dbc/Spell.dbc` and both byte-identical locale patches; deployment unverified |
| `SkillLineAbility.dbc` | 50 new rows `30900`–`30947` and `31012`–`31013` (Enchanting `333`); 40 existing rows update `MinSkillLineRank` | Required on server and both root client patches | Present in tracked DBC and both root patches; deployment unverified |
| `SpellItemEnchantment.dbc` | 62 new rows `4300`–`4361` | Required on server and both root client patches | Present in tracked DBC and both root patches; deployment unverified |
| `spellitemenchantment_dbc` SQL overlay | 64 rows `4300`–`4361` and `4400`–`4401` | Server world-table overlay matching the DBC | Present in `classic_enchanting_recipes.sql`; live application pending |
| `item_dbc` SQL overlay | 83 rows `92900`–`92976` and `93136`–`93141` | Server world-table overlay matching `Item.dbc` | Present in `classic_enchanting_recipes.sql`; live application pending |

- Locale coverage: `item_template_locale` esES names/descriptions for all 77
  new items (scrolls `Pergamino: …`, formulas `Fórmula: …`); `Spell.dbc`
  enUS/esES names and descriptions for all 55 new spells and updated
  descriptions for 15 adjusted/effect-changed classic spells;
  `SpellItemEnchantment.dbc` enUS/esES names for all 64 rows. New rows write
  Spanish only to real client slots `+0`/`+6` in tracked DBC and duplicate it
  into positional `+6` and SQL-labeled `*_Lang_esES` `+9` columns in overlays.
- Visual/UI assets: scrolls reuse display `811`; formulas reuse display
  `7798`; all spells reuse native Enchanting visual `3182`/icon `241` and
  native enchantment effect visuals; no new textures/models are added.
- Client patches: regular/HD root patches replaced `Item.dbc`,
  `SkillLineAbility.dbc` and `SpellItemEnchantment.dbc`; both locale patches
  replaced `Spell.dbc` and are byte-identical.
- Human deployment remains required for applying SQL to `acore_world`,
  synchronizing server `bin/dbc` files and distributing the four client patch
  archives; static repository checks cannot prove an installed server/client
  copy.

## Validation

Performed in this repository checkout:

- [x] ID collision checks with `python scripts/agent/check_custom_id.py`
  (`suggest`/`check` before implementation for `item_template` `92900`–`92999`,
  `spell_dbc` `91100`–`91199`, `skilllineability_dbc` `30900`–`30999`,
  `spellitemenchantment_dbc` `4300`–`4399`); reserved blocks recorded in
  `CUSTOM-CONTENT.md`.
- [x] `python scripts/agent/validate_profession_feature.py --spec
  scripts/agent/profession_specs/classic-enchanting-1-300.json` passed after
  documenting the feature and updating patches (counts, ranges, effect-53
  recipes, scroll items, reagent arrays, trainer sets, SLA thresholds,
  enchantment effect rows, recovery formulas, clone references, disenchant
  tiers, locale slots, overlay equality, existing-update scope/values and
  rollback docs, patch parity).
- [x] `python -m unittest discover -s scripts/tests -v` passed including the
  Enchanting spec regression and negative tests for clone/effect mismatches.
- [x] Workbook cross-check: 48 new recipes/items + 48 scrolls + 29 formula
  items, 62 enchantment rows, 51 new spells, 48 SLA rows, 49 trainer rows,
  12 vendor rows, 17 loot rows, 40 existing recipe updates and 40 existing SLA
  updates.
- [x] `bash scripts/apply-db-world.sh --validate` passed via Git Bash with an
  LF-normalized manifest copy (this Windows checkout has CRLF) and both SQL
  files registered in `manifest.txt`.
- [x] DBC round-trip checks: record counts, headers, string blocks, new and
  modified IDs in `Item.dbc` (+77), `Spell.dbc` (+51, 40 existing rows
  updated), `SkillLineAbility.dbc` (+48, 40 existing rows updated),
  `SpellItemEnchantment.dbc` (+62); new Spanish strings verified in real
  client slots and SQL overlays duplicated into positional and labeled esES
  columns.
- [x] Client patch checks: `scripts/mpq_tool.py validate` passed for all four
  archives, `--expect-member` checks passed for `Item.dbc`,
  `SkillLineAbility.dbc`, `SpellItemEnchantment.dbc` and `Spell.dbc`, and
  locale patch `compare --byte-identical --fail-on-diff` passed.

### Mastery validation performed

- [x] `scripts/agent/validate_profession_feature.py --spec scripts/agent/profession_specs/classic-enchanting-1-300.json` enforces the mastery contract: quality-4 BoP crafted items (ilvl 40/58, no RequiredSkill), BoP quest-reward patterns (`Flags=64`), BoP class-12 quest items, 100% boss loot rows, master NPC template/model/locale/spawn, quest skill/level/chain/relations, trainer `npcflag` updates, SLA `MinSkillLineRank` 150/225, English/Spanish localized texts, and Mastery-specific item/spell mechanics.
- [x] `python -m unittest discover -s scripts/tests -v` passed; `bash scripts/apply-db-world.sh --validate` passed; all four client MPQ archives validated and the two locale patches remained byte-identical.
- [ ] Live DEV application, server DBC deployment and in-game mastery checks remain pending human validation.


Pending human/live checks:

- [ ] Apply the world SQL manifest to `acore_world` twice and inspect rows and
  `worldserver` logs.
- [ ] Deploy updated server DBC files to `env/dist/bin/dbc` and test both
  regular and HD clients with `enUS`/`esES` patches.
- [ ] Exclude items `92900`–`92976` and raid-sourced materials from AHBot
  artificial listings per the workbook's economy rule.
- [ ] Verify in DEV: trainer templates `621`/`622`/`623` costs and cumulative
  availability of `N01`–`N30`; all 6 vendor formulas (reputation/price/BoP),
  12 drop formulas (`N37`–`N48` unbound, no conditions, one shared roll,
  visible to non-enchanters) and 11 recovery sources (6 vendor BoP/5 drop
  unbound); no
  automatic discovery of `N31`–`N48`.
- [ ] In-game acceptance matrix: all 48 new crafts and 40 adjusted recipes in
  `enUS`/`esES`; target slot/weapon/shield masks, `BaseLevel` floors and
  level-55 level-60 approximation, vellum scroll creation with Vellum III,
  direct trade enchant without vellum, one permanent enchant per item,
  reagent consumption, exact stats/ratings/school damage (including Holy/
  Nature/Arcane damage-only behavior), disenchant/sell values and formula/
  scroll localization/icons.

## Deployment and update notes

- Required deployment order: apply the world manifest (or the two SQL files in
  listed order) while the server is stopped; deploy tracked server DBC files;
  distribute `patch-Z.mpq` (regular or HD) plus the matching locale patch
  (`patch-enUS-Z.mpq` or `patch-esES-Z.mpq`); start the worldserver.
- Dependencies likely to drift: base `Item.dbc`/`Spell.dbc`/
  `SkillLineAbility.dbc`/`SpellItemEnchantment.dbc`,
  `mod-individual-progression` Enchanting templates `621`/`622`/`623` and their
  `professions.sql` regeneration, base spell IDs `7457`/`25064`–`25066`, base
  formulas `20726`–`20736` for the recovered spells, existing adjusted
  recipe/SLA rows and vendor/boss entries. Reapply both SQL files after module
  updates.
- Removal/rollback: delete owned new rows/blocks, restore tracked DBC and
  patch archives from the previous revision, and restore the 40 affected
  `spell_dbc` rows and 40 affected `skilllineability_dbc` rows from backup or
  inverse SQL. No module or core source patch is involved.
- Evidence labels: repository assets are TRACKED/static-validated; live
  database, client patch installation and in-game behavior remain UNKNOWN
  pending human validation.

## Limitations / debt

- **Module dependency:** common trainer rows target
  `mod-individual-progression` templates `621`/`622`/`623`; re-running the
  module's `professions.sql` resets those trainer rows. Reapply
  `classic_enchanting_recipes.sql` after module updates.
- **Native-only simplifications:** the level-60 `ilvl ≥ 60`/caster-60 clause
  is approximated by `BaseLevel=55`; the native check uses item `RequiredLevel`
  (falling back to `ItemLevel` only when `RequiredLevel=0`) so `ItemLevel` and
  level-0 item exclusions are approximate. "Main hand only" for one-hand weapon
  enchants and preventing dual-wield 2H Fury double bonuses are not
  data-expressible. All of these are explicit workbook-rule relaxations.
- **Existing formula descriptions:** pre-existing base formula items for the
  recovered/classic spells remain untouched and may keep older static
  description text; the new recovery formula items and updated spell
  descriptions carry the new wording. Existing base spell/enchantment rows are
  never mutated for changed effects (private clones used instead).
- Existing deployment gaps `DEBT-004` and `DEBT-007` still apply to server DBC
  and client patch parity; see [`../debt/REGISTER.md`](../debt/REGISTER.md).

## References

- [`../CUSTOM-CONTENT.md`](../CUSTOM-CONTENT.md)
- [`../reference/profession-recipe-contract.md`](../reference/profession-recipe-contract.md)
- [`../components/custom-world-sql.md`](../components/custom-world-sql.md)
- [`../components/client-assets.md`](../components/client-assets.md)
- [`data/sql/custom/db_world/classic_enchanting_recipes.sql`](../../../data/sql/custom/db_world/classic_enchanting_recipes.sql)
- [`data/sql/custom/db_world/classic_enchanting_rebalance.sql`](../../../data/sql/custom/db_world/classic_enchanting_rebalance.sql)
