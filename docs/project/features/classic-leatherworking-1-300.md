# Classic Leatherworking 1–300

Status: implemented in the control repository. World SQL, tracked DBC files,
client patch archives, tooling and documentation are updated; live database
application, server/client DBC deployment and in-game behavior remain human
deployment steps.

## Design contract

- Adds **77 new Leatherworking recipes and crafted items** (`P001`–`P077`)
  covering skill 1–300 and character level 5–60, with English/Spanish names,
  fixed stats, resistances, materials and reused model display IDs from the
  source design workbook.
  - 69 equipment pieces (`P001`–`P066`, `P075`–`P077`): leather (`subclass 2`)
    and mail (`subclass 3`), quality 2–4, item level 10–80, bind on equip
    (`bonding=2`), with fixed attribute slots and resistances from the workbook; inherited
    models, durability and sell price come from each recipe's referenced model
    item, while inherited spells, item sets, affixes, random properties and
    class/race restrictions are not copied.
  - 8 permanent leg reinforcements (`P067`–`P074`): tradeable consumables
    (`class 0`, `subclass 6`, quality 2, `bonding=0`) with effect `+PA` (attack
    power) or `+AGU` (stamina), applied through the native permanent
    enchantment slot `PERM_ENCHANTMENT_SLOT` (`SPELL_EFFECT_ENCHANT_ITEM`,
    effect `53`). One unit is consumed per application, only one reinforcement
    can be active per leg piece, and applying a new reinforcement replaces the
    existing permanent leg enchantment (including tailoring spellthreads and
    other leg armor kits). The item's `RequiredLevel` enforces the minimum
    character level for use. The garment gate uses the native effect `53`
    `Spell.dbc` `BaseLevel` check, which compares against the target garment's
    `RequiredLevel` when non-zero (falling back to `ItemLevel` only when it is
    zero); `BaseLevel` values use the workbook minimums capped at the classic
    level-60 maximum (`P073` and `P074` both use `60`). `SpellItemEnchantment.MinLevel`
    carries the same user level as the item only for
    `Player::ApplyEnchantment` stat gating. Enchantments use native `Flags=1`
    (`ENCHANTMENT_CAN_SOULBOUND`), matching standard leg kits and spellthreads
    (the enchanted garment binds and cannot be traded).
- **Acquisition:**
  - 52 recipes (`P001`–`P046` and `P067`–`P072`) are configured for the
    non-specialization Leatherworking templates provided by Grimfeather
    `mod-individual-progression` (`data/sql/world/base/professions.sql`):
    `631` (Journeyman), `632` (Expert) and `633` (Artisan), generating 74
    `trainer_spell` rows. Recipes follow the module's cumulative tier
    structure: `631` teaches recipes with minimum skill <=75 (6 rows), `632`
    teaches <=150 (16 rows), and `633` teaches all 52 classic recipes up to
    skill 300. The module maps Akham (`16728`) to `632`, resolving the previous
    DEV coverage gap. The specialization trainers `105`/`106`/`107`
    (Dragonscale, Elemental and Tribal) and classic level-45 specialization
    alternatives `29964`, `29970` and `29971` are left untouched. Reapply the
    Leatherworking SQL after updating the module, because its `professions.sql`
    recreates `trainer_spell` for `631`/`632`/`633`.
  - 25 recipes (`P047`–`P066`, `P073`–`P077`) use **pattern items**
    (`Patrón: …` in Spanish) with class `9`, subclass `1`, `spellid_1=483`
    (trigger `0`) and `spellid_2=<recipe spell>` (trigger `6`),
    `RequiredSkill=165` and `RequiredSkillRank` equal to the recipe minimum
    skill. All pattern items are visible to every player (`Flags=64`, without
    `HIDE_UNUSABLE_RECIPE`); vendor patterns are BoP (`bonding=1`) and
    boss-drop patterns are unbound (`bonding=0`):
    - 10 vendor patterns (`P048`, `P053`, `P054`, `P056`, `P057`, `P061`,
      `P065`, `P066`, `P073`, `P074`) are bind-on-pickup (`bonding=1`) and are
      sold by reputation vendors at the workbook's pre-discount gold price:
      - Timbermaw Hold (`576`) Honored (`5`): `P048` / `P073`, sold by Meilosh
        (`11557`), 8 / 6 gold;
      - Cenarion Circle (`609`): Honored (`5`) `P053` / `P074` (8 / 6 gold),
        Revered (`6`) `P061` (20 gold), sold by Mishta (`15179`);
      - Argent Dawn (`529`): Honored (`5`) `P054` (8 gold), Exalted (`7`)
        `P065` / `P066` (35 gold), sold by Hasana (`10856`, Horde) and
        Lightspark (`10857`, Alliance);
      - Thorium Brotherhood (`59`) Revered (`6`): `P056` (20 gold), sold by
        Lokhtos Darkbargainer (`12944`);
      - Zandalar Tribe (`270`) Revered (`6`): `P057` (20 gold), sold by
        Rin'wosho (`14921`).
    - 15 dungeon/raid patterns (`P047`, `P049`–`P052`, `P055`, `P058`–`P060`,
      `P062`–`P064`, `P075`–`P077`) are unbound (`bonding=0`) and drop as
      independent 30% (dungeon) or 35% (raid) boss rolls, maximum one copy per
      kill (all inside the project 30–50% boss recipe drop band):
      - Baron Rivendare (`10440`) → `P047` 30%;
      - Tendris Warpwood (`11489`) → `P049` 30%;
      - Darkmaster Gandling (`1853`) → `P050` 30%;
      - General Drakkisath (`10363`) → `P051` 30%;
      - Lord Incendius (`9017`) → `P052` 30%;
      - Magmadar (`11982`) → `P055` 35%;
      - High Priest Venoxis (`14507`) → `P058` 35%;
      - Razorgore the Untamed (`12435`) → `P059` 35%;
      - Firemaw (`11983`) → `P060` 35%;
      - Ossirian the Unscarred (`15339`) → `P062` 35%;
      - Fankriss the Unyielding (`15510`) → `P063` 35%;
      - Princess Huhuran (`15509`) → `P064` 35%;
      - Shazzrah (`12264`, MC) → `P075` 35%;
      - Vaelastrasz (`13020`, BWL) → `P076` 35%;
      - Ouro (`15517`, AQ40) → `P077` 35%.
      All 15 creature entries are used as loot template entries; the base
      `lootid` equals `entry` convention must be verified for the new bosses
      (`12264`, `13020`, `15517`) during live validation.
- **102 new item rows** (`92500`–`92595` and `93000`–`93005`): 77 crafted
  items (`92500`–`92573` and `93003`–`93005`) and 25 pattern items
  (`92574`–`92595` and `93000`–`93002`). No new crafting material item is
  added. The `93000`–`93099` aligned block is reserved for this Leatherworking
  endgame expansion (`93006`–`93099` remains free).
- **Endgame epic progression (P1–P6):** the 15 quality-4 epic pieces are BoE
  (`bonding=2`) with required level 60 and follow the same item-level ladder
  as Blacksmithing and Tailoring (P1 66, P3 74, P4 68, P5 72/78, P6 80; counts
  by phase 3/3/2/5/2). The three additions are:
  - `P075` *Emberbound Leggings / Calzas Atadas a la Brasa* — leather legs
    ilvl 66, P1, Shazzrah (`12264`) drop 35%;
  - `P076` *Dragonflame Hauberk / Coraza de Llama Dragón* — mail chest
    ilvl 74, P3, Vaelastrasz (`13020`) drop 35%;
  - `P077` *Ouro's Hide Vest / Chaleco de Piel de Ouro* — leather chest
    ilvl 78, P5, Ouro (`15517`) drop 35%.
- Adjusts **80 existing classic Leatherworking items/recipes**:
  - all 80 `item_template` rows receive absolute fixed-stat updates from the
    `Atributos` sheet; the 5 mail pieces `8187`, `8189`, `8198`, `8203` and
    `8205` also move their required character level to 40 (from 36/37/37/39/39).
    Existing names, item level, quality, models, binding, armor, resistances,
    item sets and spell effects are preserved. `4243` is included in the
    80-row absolute update even though its final fixed stats match its current
    values.
  - 37 existing recipe `spell_dbc` rows receive their final reagent arrays
    from the 42 `Costes` rows (5 recipes have two component-savings rows);
    the other 43 adjusted recipes keep their ingredients.
- **Skill-up cap:** SkillLineAbility uses `Low = min(minimum + 10, 299)` and
  `High = min(minimum + 30, 300)`, clamped to the classic 300 cap, so recipes
  do not award skill points at skill 300 once the classic cap is raised.
- No module, core source patch, new client texture/model or new client asset
  type is included. Existing native permanent-enchant UI/confirmation and the
  shared permanent leg slot are used.
- **Deliberate deviation from the workbook (garment level gate):** the
  workbook asks for a garment `ItemLevel` minimum. The native `SPELL_EFFECT_ENCHANT_ITEM`
  check compares `Spell.BaseLevel` with the garment's `RequiredLevel` when
  non-zero (item level fallback only when zero), so a true item-level gate
  would require a spell script/module or core patch. Without a module, the
  implementation uses the native `RequiredLevel` gate with the workbook values
  capped at 60 (`P073` and `P074` both require `RequiredLevel=60`); this keeps
  `P074` usable on classic level-60 pants and is documented as an accepted
  relaxation of the workbook's iLvl 65 threshold.
- **Deliberate deviation from the workbook (boss pattern binding):** the
  workbook marks boss-drop patterns as bind-on-use (`Al usar`); per project
  decision boss-drop patterns are unbound (`bonding=0`), while vendor patterns
  remain BoP (`bonding=1`).

### Permanent leg reinforcements implemented

| Key | Item | Skill min | User level | Workbook min garment iLvl | Native BaseLevel | Effect |
|---|---|---:|---:|---:|---:|---|
| `P067` | Trail Claw Patch / Refuerzo de garra de senda | 85 | 15 | 15 | 15 | +4 Attack Power |
| `P068` | Trail Bark Patch / Refuerzo de corteza de senda | 85 | 15 | 20 | 20 | +2 Stamina |
| `P069` | Frontier Claw Patch / Refuerzo de garra de frontera | 175 | 30 | 30 | 30 | +10 Attack Power |
| `P070` | Frontier Bark Patch / Refuerzo de corteza de frontera | 175 | 30 | 35 | 35 | +5 Stamina |
| `P071` | Vanguard Claw Patch / Refuerzo de garra de vanguardia | 250 | 45 | 45 | 45 | +16 Attack Power |
| `P072` | Vanguard Bark Patch / Refuerzo de corteza de vanguardia | 250 | 45 | 50 | 50 | +9 Stamina |
| `P073` | Veteran Claw Patch / Refuerzo de garra de veterano | 300 | 60 | 60 | 60 | +22 Attack Power |
| `P074` | Veteran Bark Patch / Refuerzo de corteza de veterano | 300 | 60 | 65 | 60 | +12 Stamina |

### Leveling mastery recipes implemented

Leatherworking owns two leveling mastery tiers with armor-only alternatives:
the existing physical leather cloak/jerkin plus two shared leather pieces per
tier (caster and healer). All crafted items are quality-4 BoP (no
`RequiredSkill`), patterns are BoP (`Flags=64`, `bonding=1`) delivered as fixed
quest rewards, quest items are BoP class-12 (`maxcount=1`, `SellPrice=0`) with
100% boss drops, and no new crafting material is introduced.

| Tier | Role | Crafted item | Pattern | Recipe / SLA | Model |
|---|---|---|---|---|---|
| `T1` | Physical DPS (Feral, Rogue, Hunter, Enhancement) | `93106` Expert Tracker's Cloak / Capa del Rastreador Experto | `93108` Pattern: Expert Tracker's Cloak / Patrón: Capa del Rastreador Experto | `91204` / `31002` | `30850` |
| `T1` | Balance Druid + Elemental Shaman | `93154` Expert Starfeather Mantle / Manto de Pluma Estelar del Experto | `93155` Pattern: Expert Starfeather Mantle / Patrón: Manto de Pluma Estelar del Experto | `91233` / `31020` | `28823` (Duskwing Mantle) |
| `T1` | Restoration Druid + Restoration Shaman | `93156` Expert Grovekeeper's Mantle / Manto del Guardián del Bosque Experto | `93157` Pattern: Expert Grovekeeper's Mantle / Patrón: Manto del Guardián del Bosque Experto | `91234` / `31021` | `29928` (Phytoskin Spaulders) |
| `T2` | Physical DPS (Feral, Rogue, Hunter, Enhancement) | `93107` Master Leatherworker's Jerkin / Jubón del Maestro Peletero | `93109` Pattern: Master Leatherworker's Jerkin / Patrón: Jubón del Maestro Peletero | `91205` / `31003` | `25675` |
| `T2` | Balance Druid + Elemental Shaman | `93158` Master Starfeather Leggings / Leotardos de Pluma Estelar del Maestro | `93159` Pattern: Master Starfeather Leggings / Patrón: Leotardos de Pluma Estelar del Maestro | `91235` / `31022` | `41574` (Wildfeather Leggings) |
| `T2` | Restoration Druid + Restoration Shaman | `93160` Master Grovekeeper's Leggings / Leotardos del Guardián del Bosque del Maestro | `93161` Pattern: Master Grovekeeper's Leggings / Patrón: Leotardos del Guardián del Bosque del Maestro | `91236` / `31023` | `29930` (Brusslehide Leggings) |

- **Slot progression and armor type:** T1 alternatives are leather shoulders
  (`subclass=2`), T2 alternatives are leather legs; the existing physical items
  remain cloak (T1) and chest (T2). T1/T2 slots are distinct for every role.
- **Stats and proc:** `93106` has `+13 Agi/+13 Int/+11 Sta/+6 crit/+6 hit`;
  `93107` has `+24 Agi/+18 Sta/+40 AP/+10 crit/+7 hit` plus a 15% chance when
  struck to absorb 120 damage for 8 seconds (`91206` proc aura with 15 s
  `RecoveryTime`, triggered absorb `91207`). T1 caster shoulders
  `93154` `+15 Int/+12 Sta/+20 SP/+7 crit/+5 hit/+4 haste`; T1 healer shoulders
  `93156` `+16 Int/+12 Sta/+10 Spirit/+20 SP/+5 MP5/+4 haste`; T2 caster legs
  `93158` `+24 Int/+20 Sta/+32 SP/+9 crit/+7 hit/+6 haste`; T2 healer legs
  `93160` `+24 Int/+18 Sta/+12 Spirit/+30 SP/+7 MP5/+8 haste`.
- **Models:** all display IDs exist in the tracked `ItemDisplayInfo.dbc`.
- **Master NPC:** `90501` Tessah Rotclaw / Tessah Colmillorroto (Master
  Leatherworker / Maestra peletera), fixed spawn GUID `900101` on map `0` at
  `(-2061.5, -2085.5, 9.1)`, orientation `4.0`, display ID `1882`, neutral
  faction `35`, `npcflag=2`, `unit_flags=2`, `AI=PassiveAI`; row in
  `creature_template`, `creature_template_model`, `creature_template_locale`
  (esES) and `creature`.
- **Quest chain (`quest_template` / `quest_template_addon`):** breadcrumb
  `91103` offers at capital trainers `5564`, `5811` and ends at the master;
  tier trials `91104` and `91105` start and end at the master.
  `MinLevel`/`RequiredSkillID`/`RequiredSkillPoints` are `30/165/150` for
  breadcrumb and T1 and `45/165/225` for T2 (`PrevQuestID` chain breadcrumb →
  T1 → T2). The trials deliver **all** patterns of their tier as fixed
  `RewardItem1..3` rewards (amount 1, no `RewardChoiceItemID*`): `91104`
  grants `93108`, `93155`, `93157`; `91105` grants `93109`, `93159`, `93161`.
  Each trial requires the tier quest item via `RequiredItemId1`. All quests
  have English `quest_template` text and esES `quest_template_locale`,
  `quest_request_items_locale` and `quest_offer_reward_locale` text.
- **Quest titles:** `91103` The Old Hunter's Trail / El rastro del viejo
  cazador; `91104` Tuten'kash's Prey / La presa de Tuten'kash; `91105` The
  Unbroken Hide / La piel que no se rompe. The rebalance SQL sets the two
  capital trainer `creature_template.npcflag` rows to the absolute value `83`
  (gossip 1 + questgiver 2 + trainer 16 + profession trainer 64);
  `creature_queststarter` and `creature_questender` carry the exact relations.
- **Loot and DBC rows:** `creature_loot_template` rows `(7355, 93110)` and
  `(12258, 93111)` use `Chance=100`, `MinCount=1`, `MaxCount=1`,
  `Reference=0`, `QuestRequired=0`, `LootMode=1` and `GroupId=0`. `Item.dbc`
  receives `93106`–`93111` and `93154`–`93161`, `Spell.dbc` receives
  `91204`–`91207` and `91233`–`91236`, `SkillLineAbility.dbc` receives
  `31002`–`31003` and `31020`–`31023`; the SQL file contains matching
  `item_dbc`, `spell_dbc` and `skilllineability_dbc` overlays, and the four
  client MPQs are updated from the tracked DBCs.
- **Crafting reagents:** all T1 alternatives use `4234`×6, `4236`×1, `2321`×2;
  all T2 alternatives use `4304`×8, `8172`×1, `4291`×2. All reagent IDs are
  existing base items; no new crafting material item is created.

## Ownership and files

Paths are relative to the repository root unless explicitly noted.

| Layer | Files / paths | Responsibility |
|---|---|---|
| World SQL | `data/sql/custom/db_world/classic_leatherworking_recipes.sql` | New crafted items, locales, item DBC overlay, recipe/use spells, SkillLineAbility, enchantment definitions, trainer rows, vendor rows and dungeon/raid pattern drops |
| World SQL | `data/sql/custom/db_world/classic_leatherworking_rebalance.sql` | 80 existing item fixed-stat/required-level updates and 37 existing recipe reagent updates |
| World manifest | `data/sql/custom/db_world/manifest.txt` | Registers both SQL files after Classic Jewelry |
| DBC / client assets | `dbc/Item.dbc`, `dbc/Spell.dbc`, `dbc/SkillLineAbility.dbc`, `dbc/SpellItemEnchantment.dbc` | Tracked server/client DBC resources aligned with SQL overlays |
| Client patches | `client_patches/regular_client/patch-Z.mpq`, `client_patches/hd_client/patch-Z.mpq` | Carry updated `Item.dbc`, `SkillLineAbility.dbc` and `SpellItemEnchantment.dbc` |
| Client patches | `client_patches/patch-enUS-Z.mpq`, `client_patches/patch-esES-Z.mpq` | Carry the canonical bilingual `Spell.dbc` with 85 new rows and 37 modified recipe rows |
| Tooling | `scripts/agent/validate_profession_feature.py`, `scripts/agent/profession_specs/classic-leatherworking-1-300.json`, `scripts/tests/test_profession_validator.py` | Adds leatherworking recipe subclass, pattern binding overrides, non-contiguous trainer recipe ranges, permanent-enchantment (effect `53`) validation, classic skill-cap validation, verified Quality-4 band 61-85 and non-equipment disenchant handling |
| Documentation | `docs/project/features/classic-leatherworking-1-300.md`, `docs/project/CUSTOM-CONTENT.md`, `docs/project/components/custom-world-sql.md`, `docs/project/components/client-assets.md`, indexes, reference and learnings | Design, IDs, contracts and evidence |

## Identifier allocation

Follow [`../decisions/ADR-0008-custom-id-allocation-policy.md`](../decisions/ADR-0008-custom-id-allocation-policy.md).
Blocks are recorded in [`../CUSTOM-CONTENT.md`](../CUSTOM-CONTENT.md).

| Namespace | Block / IDs | Status | Evidence / contract |
|---|---|---|---|
| `item_template` / `Item.dbc` | reserved `92500`–`92599` and `93000`–`93099`; used `92500`–`92595`, `93000`–`93005`, `93106`–`93111` and `93154`–`93161` | active | 116 items: crafted `92500`–`92573`, `93003`–`93005`, `93106`–`93107`, `93154`–`93158`/`93160`; patterns `92574`–`92595`, `93000`–`93002`, `93108`–`93109`, `93155`–`93161` odd IDs; quest items `93110`–`93111`; tracked DBC and root patches |
| `spell_dbc` / `Spell.dbc` | reserved `90500`–`90599`; used `90500`–`90584` plus mastery `91204`–`91207` and `91233`–`91236` | active | 93 spell rows: 83 recipe spells (including `91204`–`91205`, `91233`–`91236`), 8 permanent-reinforcement use spells `90574`–`90581` and mastery proc/absorb `91206`–`91207`; SQL overlay, tracked DBC and both locale patches |
| `skilllineability_dbc` / `SkillLineAbility.dbc` | reserved `30500`–`30599`; used `30500`–`30576` plus mastery `31002`–`31003` and `31020`–`31023` | active | 83 recipe rows (skill `165`) in SQL overlay, tracked DBC and root patches |
| `spellitemenchantment_dbc` / `SpellItemEnchantment.dbc` | reserved `4000`–`4099`; used `4000`–`4007` | active | 8 permanent leg reinforcement enchantments in SQL overlay, tracked DBC and root patches |
| `creature_loot_template` | bosses `10440`, `11489`, `1853`, `10363`, `9017`, `11982`, `14507`, `12435`, `11983`, `15339`, `15510`, `15509`, `12264`, `13020`, `15517`; patterns `92574`–`92595`, `93000`–`93002` | active | 15 new pattern drop rows; not a new ID namespace; boss lootid equals entry |
| `npc_vendor` | existing vendors `11557`, `15179`, `10856`, `10857`, `12944`, `14921`; patterns `92574`–`92595` | active | 13 new vendor rows for vendor patterns; no new NPC IDs |

New IDs follow the source catalog order for `P001`–`P074`: crafted item
`92500 + (nnn - 1)`, recipe spell `90500 + (nnn - 1)`, SkillLineAbility
`30500 + (nnn - 1)`; pattern items use `92574` onwards in catalog order
(`P047`–`P066`, then `P073`, `P074`), and permanent reinforcement
use spells/enchantments use `90574`–`90581` / `4000`–`4007` in `P067`–`P074`
order. The expansion `P075`–`P077` uses new item block IDs `93000`–`93002`
(patterns) and `93003`–`93005` (crafted), recipe spells `90582`–`90584` and
SkillLineAbility `30574`–`30576`.

## Database contract

- World SQL files and manifest positions: `classic_leatherworking_recipes.sql`
  (item 29), `classic_leatherworking_rebalance.sql` (item 30). Both follow
  Classic Jewelry and have no ordering dependency on earlier custom SQL files.
- `classic_leatherworking_recipes.sql` is transactional and idempotent for
  its owned ranges: it deletes only item IDs `92500`–`92595` and
  `93000`–`93005`, locale rows, item DBC overlay rows, new spell IDs
  `90500`–`90584`, SkillLineAbility rows `30500`–`30576`,
  `spellitemenchantment_dbc` rows `4000`–`4007`, trainer rows for trainers
  `631`/`632`/`633` in `90500`–`90573`, its vendor rows and boss pattern drop
  rows before recreating them.
- Required base tables/data: `item_template`, `item_template_locale`,
  `item_dbc`, `spell_dbc`, `skilllineability_dbc`, `spellitemenchantment_dbc`,
  `trainer_spell`, `npc_vendor`, `creature_loot_template`, Leatherworking skill
  line `165`, module trainer templates `631`/`632`/`633` from
  `mod-individual-progression` (`data/sql/world/base/professions.sql`),
  faction vendor IDs above, base material item IDs and boss entries above
  (including `12264`, `13020` and `15517`).
  Trainer money costs follow the shared classic trainer rank costs. The module
  maps Akham (`16728`) to `632`; no DEV database is available in this host.
  Reapply this SQL after module updates because `professions.sql` recreates
  `trainer_spell` for `631`/`632`/`633`.
- Recipes use spell effect `24` (`SPELL_EFFECT_CREATE_ITEM`) with
  `EffectItemType_1` pointing to the crafted item. SkillLineAbility uses
  `MinSkillLineRank = minimum skill`, `AcquireMethod = 0`, and the workbook
  yellow/green/gray thresholds (`+10/+20/+30`) clamped to the classic cap:
  `TrivialSkillLineRankHigh = min(minimum + 30, 300)` and
  `TrivialSkillLineRankLow = min(minimum + 10, High - 1)`, so no recipe awards
  skill points at skill 300 beyond the classic cap.
- Permanent leg reinforcements use item use spells with `Effect_1 = 53`
  (`SPELL_EFFECT_ENCHANT_ITEM`), `EquippedItemClass=4`,
  `EquippedItemSubclass=31`, `EquippedItemInvTypes=128` (legs), and
  `EffectMiscValue_1` pointing to the matching `spellitemenchantment_dbc` row
  (`Effect_1=5`, `EffectArg_1=38` for attack power or `7` for stamina,
  `Flags=1` `ENCHANTMENT_CAN_SOULBOUND`). The item's `RequiredLevel` enforces
  the minimum user level for use; `SpellItemEnchantment.MinLevel` carries the
  same level and gates the stat effect in `Player::ApplyEnchantment`. Use
  spells carry the native `Spell.dbc` `BaseLevel` garment-level check
  (`15/20/30/35/45/50/60/60`, capped at the classic level-60 maximum). The
  native core compares `BaseLevel` against the target garment's `RequiredLevel`
  when non-zero (item-level fallback only when zero), so the workbook's iLvl
  65 threshold for `P074` is deliberately relaxed to the level-60 cap.
- `classic_leatherworking_rebalance.sql` applies absolute idempotent updates
  to 80 existing `item_template` rows (fixed stat columns for all 80 plus
  `RequiredLevel` for the 5 listed items) and inserts/updates 37 existing
  recipe `spell_dbc` rows (reagent columns only). Existing item names, item
  levels, quality, models, binding, armor, resistances, item sets and spell
  effects are preserved.
- No character-database migration, module or core patch is needed beyond
  normal world SQL application and DBC/client deployment.
- **Rollback/removal**: delete the owned new ranges (`item_template`
  `92500`–`92595` and `93000`–`93005`, locale, `item_dbc`, `spell_dbc`
  `90500`–`90584`, `skilllineability_dbc` `30500`–`30576`,
  `spellitemenchantment_dbc` `4000`–`4007`, trainer/vendor/boss loot rows),
  restore tracked DBC files and
  patch archives from the previous revision, and **restore the 80 affected
  `item_template` rows and 37 affected `spell_dbc` rows from backup or inverse
  SQL** (`classic_leatherworking_rebalance.sql` is not reverted by deleting
  new IDs). Mastery trainer questgiver flags are two additional affected
  `creature_template` rows (`5564`/`5811` `npcflag` 83/83; 2 total). Preserve item armor, resistances, item sets and spell effects when
  restoring. The golden rollback source is the pre-change base rows backup or
  an inverse SQL update for each target ID.
- Profession spec:
  `scripts/agent/profession_specs/classic-leatherworking-1-300.json`, validated
  with `scripts/agent/validate_profession_feature.py --spec <spec>`.

## DBC and client contract

| Asset / DBC | Records / rows | Server / client requirement | Evidence or deployment status |
|---|---|---|---|
| `Item.dbc` | 116 new rows `92500`–`92595`, `93000`–`93005`, `93106`–`93111` and `93154`–`93161` | Required on server and both root client patches | Present in tracked `dbc/Item.dbc` and both root patches; deployment unverified |
| `Spell.dbc` | 93 new rows `90500`–`90584`, `91204`–`91207` and `91233`–`91236`; 37 existing recipe rows with updated reagents | Required on server and client | Present in tracked bilingual `dbc/Spell.dbc` and both byte-identical locale patches; deployment unverified |
| `SkillLineAbility.dbc` | 83 new rows `30500`–`30576`, `31002`–`31003` and `31020`–`31023` (Leatherworking `165`) | Required on server and both root client patches | Present in tracked DBC and both root patches; deployment unverified |
| `SpellItemEnchantment.dbc` | 8 new rows `4000`–`4007` | Required on server and both root client patches | Present in tracked DBC and both root patches; deployment unverified |
| `spellitemenchantment_dbc` SQL overlay | 8 rows `4000`–`4007` | Server world-table overlay matching the DBC | Present in `classic_leatherworking_recipes.sql`; live application pending |

- Locale coverage: `item_template_locale` esES rows for all 116 new items;
  pattern names use `Patrón: <nombre>` and descriptions
  `Te enseña a crear <nombre>.`; `Spell.dbc` enUS/esES names and descriptions
  for all new recipe/use spells (including the native garment-level requirement
  and soulbound note on reinforcement use spells); `SpellItemEnchantment.dbc`
  enUS/esES names for all 8 reinforcements. New Spell rows write Spanish only
  to the real client slot `+6` (`142`/`159`/`176`/`193`) and the SQL overlay
  duplicates Spanish into the positional slot and the `*_Lang_esES` column
  (`+9`).
- Visual/UI assets: new crafted items reuse existing display IDs from the
  workbook; new pattern items reuse existing pattern icon display ID `1102`;
  no new textures or models are added.
- Human deployment remains required for applying SQL to `acore_world`,
  synchronizing server `bin/dbc` files (including `SpellItemEnchantment.dbc`)
  and distributing the four client patch archives; static repository checks
  cannot prove an installed server/client copy.

## Validation

Performed in this repository checkout:

- [x] ID collision checks with `python3 scripts/agent/check_custom_id.py`
  (`check` for ranges `92500`–`92599`, `93000`–`93099`, `90500`–`90599`,
  `30500`–`30599` and `4000`–`4099`; item/spell/SLA returned no evidence,
  `93000` has no `item_template`/`Item.dbc` evidence and only intentional
  numeric mentions in the separate `ItemExtendedCost.dbc` namespace, enchant
  range returned only textual SQL mention review hits, and tracked
  `SpellItemEnchantment.dbc` had no base/project row above `3909`); reserved
  blocks recorded in `CUSTOM-CONTENT.md`. Live DEV/MySQL and upstream live
  checks remain pending because no DEV database is reachable in this host.
- [x] `python3 -m unittest discover -s scripts/tests -v` passed (53 tests),
  including the new Leatherworking spec, classic skill-cap validation, expanded
  Quality-4 band, non-equipment disenchant and permanent-enchantment validator
  tests.
- [x] `bash scripts/apply-db-world.sh --validate` passed (via Git Bash with an
  LF-normalized manifest copy in this Windows checkout) with both new SQL
  files registered in `manifest.txt`.
- [x] Generated SQL row/column counts checked and workbook cross-checked
  against base item model data: 116 items (102 original + 14 mastery), 116
  locales, 116 item DBC rows, 93 new spells (4 mastery armor recipes), 83
  SkillLineAbility rows, 8 enchantment rows, 74 trainer rows, 13 vendor rows,
  17 boss loot rows, 80 item updates and 37 recipe reagent updates; all recipe
  reagents contiguous and unique; all 80 item updates use
  only stat columns plus `RequiredLevel` for the 5 level changes; all 37 recipe
  updates use only reagent columns; SkillLineAbility trivial thresholds are
  clamped at 300; enchantment rows use `Flags=1`; all 25 patterns are visible
  (`Flags=64`), the 10 vendor patterns are BoP and the 15 boss-drop patterns
  are unbound (`bonding=0`) at 30–35%; all 15 epic pieces are BoE and use the
  P1–P6 item-level ladder; use spells use native `BaseLevel` values capped
  at 60.
- [x] DBC round-trip checks: record counts, headers, string blocks, unchanged
  row preservation and expected new/modified IDs in `Item.dbc`, `Spell.dbc`,
  `SkillLineAbility.dbc` and `SpellItemEnchantment.dbc`; localized new strings
  verified in real 3.3.5a DBC slots (`enUS`/`esES`) and SQL overlays verified
  at positional and labeled `esES` columns.
- [x] Client patch member checks: all replaced members decompress to the
  tracked DBC bytes, unchanged members and hash placements are preserved, both
  locale patches remain byte-identical, and standard MPQ lookup starting from
  `TABLE_OFFSET` resolves every member including `(listfile)`.
- [x] `python3 scripts/agent/validate_profession_feature.py --spec
  scripts/agent/profession_specs/classic-leatherworking-1-300.json` passed
  (ranges/counts, recipes/items, reagents, trainers/SLA, classic skill cap,
  all crafted equipment BoE with no equip skill, pattern vendor/reputation
  rows, boss pattern drops, disenchant tiers, locale slots, SQL overlays,
  existing-update scope and rollback docs, client patch parity).
- [x] `python3 scripts/mpq_tool.py validate` passed for all four client patch
  archives and `compare --byte-identical --fail-on-diff` passed for the locale
  pair.

### Mastery validation performed

- [x] `scripts/agent/validate_profession_feature.py --spec scripts/agent/profession_specs/classic-leatherworking-1-300.json` enforces the mastery contract: quality-4 BoP armor alternatives (ilvl 40/58, no RequiredSkill), valid display IDs in `ItemDisplayInfo.dbc`, BoP patterns (`Flags=64`) and fixed quest rewards delivering all three tier patterns, BoP class-12 quest items, 100% boss loot rows, master NPC template/model/locale/spawn, quest skill/level/chain/relations, trainer `npcflag` updates, SLA `MinSkillLineRank` 150/225, English/Spanish localized texts, and native absorb proc mechanics.
- [x] `python -m unittest discover -s scripts/tests -v` passed; `bash scripts/apply-db-world.sh --validate` passed; all four client MPQ archives validated and the two locale patches remained byte-identical.
- [ ] Live DEV application, server DBC deployment and in-game mastery checks remain pending human validation.


Pending human/live checks:

- [ ] Apply the world SQL manifest to `acore_world` twice and inspect rows and
  `worldserver` logs.
- [ ] Deploy updated server DBC files to `env/dist/bin/dbc` (including
  `SpellItemEnchantment.dbc`) and test both regular and HD clients with
  `enUS`/`esES` patches.
- [ ] Confirm the installed `mod-individual-progression` trainer templates
  `631`/`632`/`633` are present and visible with the 6/16/52 recipe rows;
  reapply `classic_leatherworking_recipes.sql` if the module's
  `professions.sql` is run again, because it recreates all `trainer_spell`
  rows for those templates.
- [ ] In-game acceptance matrix: trainer learning costs/skill-ups for
  `P001`–`P046` and `P067`–`P072` at trainer templates `631`, `632` and `633`,
  including no skill-up at skill 300 after raising the cap; faction vendor reputation visibility and
  pattern learning for the 10 vendor recipes, unbound dungeon/raid pattern
  drops visible to all players for the 15 dropped recipes (including Shazzrah
  `P075`, Vaelastrasz `P076` and Ouro `P077` at 35% with no loot conditions),
  all material consumption, crafted item stats
  and required levels, permanent leg reinforcement replacement/competition with
  spellthreads and other leg kits, native garment-level gate behavior
  (especially `P073`/`P074` requiring `RequiredLevel=60` classic legs),
  user-level gating, soulbinding via `Flags=1`, single-unit consumption,
  disenchant behavior, item locales and icons. Verify material consumption
  leaves nothing consumed on failed casts and persists the enchant across
  reconnect.
- [ ] Workbook operational checks that cannot be verified from this repository:
  - review AHBot auctions, dungeon currency vendors and Playerbots equipment
    generation to exclude patterns, raid pieces and progression materials from
    automatic generation/sale while allowing player sales;
  - verify the classic Naxxramas Frozen Rune (`22682`) acquisition route and
    wall-rune access before publishing `P065`/`P066` (avoid level-80
    Naxxramas dependency);
  - verify that the new bosses `12264`, `13020` and `15517` have `lootid` equal
    to their `entry` and that their loot templates are available in the live
    world database before publishing `P075`–`P077`;
  - verify special teaching checks for `15138`, `18258` and `22661`–`22666`.

## Deployment and update notes

- Required deployment order: apply the world manifest (or the two new SQL files
  in listed order) while the server is stopped; deploy tracked DBC files to
  the server DBC directory; distribute `patch-Z.mpq` (regular or HD) plus the
  matching locale patch (`patch-enUS-Z.mpq` or `patch-esES-Z.mpq`); start the
  worldserver.
- Dependencies likely to drift: base `Item.dbc`/`Spell.dbc`/`SkillLineAbility.dbc`/
  `SpellItemEnchantment.dbc`, `mod-individual-progression` trainer templates
  `631`/`632`/`633` and their classic rank costs, vendor/boss creature entries
  and their `lootid` mapping, base material item IDs and the existing
  `spell_dbc` overlay behavior. Re-check generated rows after
  upstream/client/module baseline updates.
- Removal/rollback: delete owned new rows/blocks, restore tracked DBC and
  patch archives from the previous revision, and restore the 80 affected base
  `item_template` rows plus the 37 modified `spell_dbc` rows from backup or
  inverse SQL. No module or core source patch is involved.
- Evidence labels: repository assets are TRACKED/static-validated; live
  database, client patch installation and in-game behavior remain UNKNOWN
  pending human validation.

## Limitations / debt

- **Module trainer dependency:** trainer rows target
  `mod-individual-progression` templates `631`/`632`/`633` (created by its
  `professions.sql`, where Akham `16728` maps to `632`). Re-running that module
  SQL overwrites `trainer_spell` for those templates; reapply
  `classic_leatherworking_recipes.sql` after module updates. The stock
  AzerothCore templates `61`/`62`/`63` are not targeted.
- The native effect `53` garment check compares `Spell.BaseLevel` with the
  target item's `RequiredLevel` when non-zero (falling back to `ItemLevel` when
  zero). Because no module/core patch is used, the workbook's garment `ItemLevel`
  minimum is relaxed to these native thresholds, capped at 60 (`P073` and
  `P074` both require `RequiredLevel=60`); true iLvl gating (notably the
  workbook's iLvl 65 for `P074`) is intentionally not implemented.
- Existing deployment gaps `DEBT-004` and `DEBT-007` still apply to server DBC
  and client patch parity; see [`../debt/REGISTER.md`](../debt/REGISTER.md).

## References

- [`../CUSTOM-CONTENT.md`](../CUSTOM-CONTENT.md)
- [`../reference/profession-recipe-contract.md`](../reference/profession-recipe-contract.md)
- [`../components/custom-world-sql.md`](../components/custom-world-sql.md)
- [`../components/client-assets.md`](../components/client-assets.md)
- [`data/sql/custom/db_world/classic_leatherworking_recipes.sql`](../../../data/sql/custom/db_world/classic_leatherworking_recipes.sql)
- [`data/sql/custom/db_world/classic_leatherworking_rebalance.sql`](../../../data/sql/custom/db_world/classic_leatherworking_rebalance.sql)
