# Classic Engineering 1–300

Status: implemented in the control repository. World SQL, tracked DBC files,
client patch archives, tooling and documentation are updated; live database
application, server/client DBC deployment and in-game behavior remain human
deployment steps.

## Design contract

- Adds **56 new Engineering recipes and crafted items** (`I001`–`I056`) for
  skill 1–300 and character level 1–60, with English/Spanish names, materials
  and qualities from the source workbook.
  - `I001`–`I038` are trainer recipes. The 32 common recipes are taught by the
    non-specialization Engineering templates from
    `mod-individual-progression` (`data/sql/world/base/professions.sql`):
    **626** (Journeyman, minimum skill <=75: 7 recipes), **627** (Expert,
    <=150: 15 recipes) and **628** (Artisan, all 32 common recipes). The six
    specialization recipes are taught by the base specialist trainer
    templates **103** (Goblin: `I021`, `I027`, `I036`) and **109** (Gnomish:
    `I022`, `I026`, `I035`) with `ReqAbility1` `20222` (Goblin) or `20219`
    (Gnomish). That produces **60 `trainer_spell` rows**. The module's
    `professions.sql` deletes and recreates the `626`/`627`/`628` rows;
    reapply this feature's SQL after updating that module.
  - `I039`–`I056` are level-60 **schematics** (`Esquema: …` in Spanish, class
    `9`, subclass `3`, display `15274`, `Flags=0x40` and `RequiredSkill=202`
    rank `300`). All schematics are visible to every player, including those
    without Engineering or the branch specialization. Vendor schematics are
    BoP (`bonding=1`); boss-drop schematics are unbound (`bonding=0`). Branch
    schematics additionally carry `requiredspell` `20222`/`20219` so the
    incompatible specialization cannot learn them. No trainer or automatic
    discovery teaches them.
    - **8 vendor schematics:** Lokhtos Darkbargainer (`12944`, Thorium
      Brotherhood `59`, Honored `5`, 5 gold) sells `I039`/`I040`; Quartermaster
      Miranda Breechlock (`11536`, Argent Dawn `529`, Friendly `4`, 3 gold;
      Revered `6`, 9 gold) sells `I041`/`I042`; Mishta (`15179`, Cenarion
      Circle `609`, Friendly `4`, 3 gold; Revered `6`, 9 gold) sells
      `I043`/`I044`; Rin'wosho the Trader (`14921`, Zandalar Tribe `270`,
      Honored `5`, 6 gold) sells `I049`/`I050`.
    - **10 boss-drop schematics (all in the project 30–50% boss recipe drop
      band):** `I045` Golem Lord Argelmach (`8983`) 30%, `I046` Darkmaster
      Gandling (`1853`) 30%, `I047` General Drakkisath (`10363`) 30%, `I048`
      Cannon Master Willey (`10997`) 30%, `I051` Golemagg (`11988`) 45%,
      `I052` Garr (`12057`) 40%, `I053` Chromaggus (`14020`) 50%, `I054`
      Broodlord Lashlayer (`12017`) 45%, `I055` Ossirian (`15339`) 50% and
      `I056` Kurinnaxx (`15348`) 40%. Workbook chances below 30% were raised to
      30% by the global normalization. Each row is one shared roll per kill,
      maximum one copy, with no loot `conditions`; the schematics are visible
      and lootable by every player. Branch learning restrictions for
      `I052`/`I053` remain on the schematic's `requiredspell` (`20222`/`20219`).
- **Branches and crafting:** common recipes are available to any engineer;
  branch trainer/schematic acquisition is restricted by `ReqAbility1` /
  `requiredspell`. Branch trinkets (`I022`, `I026`, `I027`, `I035`, `I036`,
  `I049`, `I050`, `I053`) also carry the branch `requiredspell` so retaining
  the specialization is required to equip/activate them. Branch bombs
  (`I021`, `I052`) do not require the specialization to use, matching the
  workbook rule that both specialists can use their colleague's bombs when
  the skill requirement is met. No core/module crafting script was added: a
  player who somehow keeps a learned recipe after losing the specialization is
  not blocked from casting that recipe, but acquisition and branch-trinket
  activation are gated natively.
- **Item classes, binding and requirements** follow the base engineering
  conventions and workbook rules:
  - Goggles are cloth head armor (`class 4`, subclass `1`), plate helms/chests
    are plate (`subclass 4`, inventory `1`/`5`), trinkets are armor subclass
    `0` inventory `12`; all are BoP (`bonding=1`), require Engineering `202`
    at the catalog's `Ing. de uso` rank, and use the catalog character level.
  - Weapons (`I005`, `I011`, `I017`, `I025`, `I034`, `I047`, `I055`) are
    BoE (`bonding=2`) guns/bows/crossbows with `RequiredSkill=0` and ranged
    damage/delay from the workbook `Armas` sheet.
  - Ammunition (`I001`, `I007`, `I013`, `I023`, `I028`, `I039`, `I040`) is
    class `6` arrows/bullets, stack `1000`, `RequiredLevel` from the catalog,
    and carries the workbook DPS as item damage (`4–5`, `8–9`, `12–13` for the
    half-point entries). Leveling ammo yields `400` per craft; `I039`/`I040`
    yield `1000`.
  - Bombs (`I002`, `I014`, `I021`, `I032`, `I052`), filters (`I041`, `I043`)
    and signals (`I008`, `I038`) are tradeable consumables; tools/services
    (`I020`, `I048`) are tradeable; scopes (`I037`, `I054`) are tradeable and
    consumed on application. Items with a non-zero `Ing. de uso` carry the
    matching native `RequiredSkill=202`/`RequiredSkillRank` gate.
  - Equipment quality follows the workbook: unusual (`2`) through level 39,
    rare (`3`) from level 40 and epic (`4`) for raid schematic equipment
    (`I051` MC ilvl 68, `I053`/`I055`/`I056` BWL/AQ20 ilvl 72). Leveling
    equipment item level is use level + 5; level-60 rare equipment uses 63.
    `I045`/`I046`/`I047` are dungeon-dropped rares at ilvl 63;
    `I049`/`I050` are vendor rares at ilvl 63. Non-equipment is common quality
    1. Disenchant metadata is derived from actual quality/item level/class via
    the verified tier rules rather than copied from display models.
  - Explicit vendor sell prices are used where the workbook is silent:
    equipment `max(1, ilvl² + (quality-1)*1000 + skill*2)`, other crafted
    outputs `max(1, skill*2 + ilvl²/4 + (quality-1)*200)` and ammo
    `max(1, ilvl/4)` copper.
- **Native mechanics implemented:**
  - Bombs are native area spells (`Effect_1=2` school damage, cast time 1 s,
    30 yd range, 5 yd radius, `MaxTargets=5`, `SPELL_ATTR2_CANT_CRIT`) on the
    native engineering bomb item category `24`/60000 ms, so they share the
    60-second grenade cooldown and cannot crit or scale with spell power.
    `I032` also applies a 30% speed slow for 4 s via aura `33`; `I036` is a
    30 yd single-target Fire trinket use. `I021`/`I052` use Fire/physical
    damage respectively.
  - Trinkets use the native 2-minute self cooldown (`spellcooldown_1=120000`)
    and normally the shared trinket category `1141`/20000 ms. `I036` Recoil
    Mortar is the workbook exception: it keeps its 120 s self cooldown but uses
    bomb category `24`/60000 ms instead of `1141`/20000 ms to block bombs for
    60 s. Passive stats are item stats; active effects are native auras (`29`
    stat, `24` periodic energize, `69` school absorb, `13`/`135` spell power,
    `99`/`124` attack power, `33` slow, `125` threat percent, `8` periodic
    heal) or direct school damage. `I010`/`I035` restore mana in five 2-second
    pulses; `I026` heals in three 2-second pulses; `I016`/`I029`/`I053` absorb
    physical/Nature/magic damage with aura `69`.
  - Filters use the native protection-potion absorb pattern (aura `69`,
    Shadow mask `32` / Nature mask `8`, 550 absorption, 2 min) and are class
    0 subclass 1 so they share the native potion cooldown category `4`/60000
    ms, combat lockout and same-school absorb behavior with protection
    potions. The workbook's 120 s filter cooldown is intentionally normalised
    to the native 60 s protection-potion category.
  - Scopes use permanent item enchant effect `53` against ranged weapons
    (`EquippedItemClass=2`, `EquippedItemSubclass=262156`) and two new
    `SpellItemEnchantment` rows (`4200` +5, `4201` +9 ranged crit rating,
    `EffectArg=20`, `Flags=1` to bind the weapon). The scope is consumed on
    application and replaces the previous permanent ranged enchantment.
  - `I020` Evacuation Line uses the native Slow Fall aura for 8 s and a 5-min
    category `1199` cooldown shared with Parachute Cloak (`10518`, updated to
    the same category/cooldown in the rebalance SQL). It is consumed on use.
  - `I048` Maintenance Automaton summons a new repair-only creature template
    `90400` (reuses the Field Repair Bot model display `14379`, duplicate
    model row, `npcflag=4096` repair only, no vendor flags) for 3 min, 5-second
    cast, blocked in combat, on native category `1193`. Field Repair Bot 74A
    item `18232` is updated to a 15-min category cooldown so both share the
    same cooldown; the new template never buys/sells and charges normal repair
    prices.
  - `I008` Rescue Light and `I038` Rally Beacon reuse the existing
    persistent-area smoke-flare visuals (green `7980` for Rescue Light, white
    `7979` approximating the workbook's golden beacon) with 30 s / 90 s
    durations, 30 yd / 60 yd ranges and a shared 2-minute signal category
    `1168` cooldown.
- **Deliberate simplifications/limits (workbook mechanics not natively
  expressible without a module/core patch):**
  - `I014` Shrapnel Mine is a direct thrown 5-yard physical area explosion
    rather than a placed 2-second delayed mine; no new gameobject/creature
    script or core patch is introduced.
  - `I021` Demolition Charges does not deal double damage to mechanicals;
    `I052` Sulfur Bomb ignores no armor on impact. Both retain the workbook
    base damage/school and native bomb category. Per-target creature-type or
    per-impact armor-ignore logic requires a spell script/module.
  - `I032` Frost Grenade uses the native 4-second slow; a separate 2-second
    PvP duration and explicit boss exclusion are not data-expressible and rely
    on native creature/CC immunity behavior.
  - `I008`/`I038` are visible to nearby players; the workbook's "only one per
    group" cap is not enforced by a script (the shared 2-minute cooldown is).
  - `I048` is a native repair-only NPC summon; restricting interaction to the
    summoner's party/raid is not implemented without a script. The summon
    uses the native repair service at normal prices and has no vendor flags.
  - `I020` uses native Slow Fall; ending early on landing depends on native
    aura behavior and must be checked in game.
  - Filter reuse time follows the base protection-potion category `4`/60 s
    instead of the workbook's 120 s, so filters share the existing potion
    lockout cadence.
  - Trinket shared cooldown/equip-lockout behavior relies on native item
    category/cooldown handling (with `I036` using bomb category `24`); the
    workbook's 30-second post-equip lockout is not separately configured.
- Adjusts **29 existing classic Engineering recipes** (`R001`–`R029`) from
  the `Ajustes` sheet: every recipe spell receives its final reagent array
  and fixed yield (`EffectBasePoints_1 = new batch - 1`,
  `EffectDieSides_1 = 1`). Existing skill requirements, learning sources,
  statistics and effects are intentionally preserved. No use spell is mutated.
- Adds **2 existing cooldown-alignment updates**: Parachute Cloak (`10518`)
  joins category `1199`/5 min with Evacuation Line, and Field Repair Bot 74A
  (`18232`) joins the 15-min category cooldown with Maintenance Automaton.
- No new crafting materials, NPCs, modules or core source patches are added.
  The only new summon NPC template is `90400` for the maintenance service.

### Leveling mastery recipes implemented

The profession also owns two leveling mastery tiers with **quality-4 BoP crafted items** (no `RequiredSkill` to equip), **BoP quest-reward patterns** (`Flags=64`, `bonding=1`), **BoP class-12 quest items** (`maxcount=1`, `SellPrice=0`) and 100% boss drops. The seven professions share the reusable mastery contract; this profession keeps its two mastery recipes and no new crafting material is introduced.

| Tier | Level / skill / iLvl | Crafted item | Pattern reward | Quest item | Boss and dungeon | Recipe / SLA |
|---|---|---|---|---|---|---|
| `T1` | 30 / 150 / 40 | `93124` Precision Goggles / Gafas de Precisión | `93126` Schematic: Precision Goggles / Esquema: Gafas de Precisión | `93128` Thermaplugg's Master Gear / Engranaje Maestro de Thermaplugg | `7800` Mekgineer Thermaplugg in Gnomeregan (100%) | `91217` / `31008` |
| `T2` | 45 / 225 / 58 | `93125` Gadget Core / Núcleo de Artilugio | `93127` Schematic: Gadget Core / Esquema: Núcleo de Artilugio | `93129` Grimlok's Capacitor / Capacitor de Grimlok | `4854` Grimlok in Uldaman (100%) | `91218` / `31009` |

`IM01` is cloth head armor (goggles) with +13 Agility, +13 Intellect, +11 Stamina, +7 hit rating and +7 critical strike rating. `IM02` is a unique-equipped trinket with +8 to all five primary attributes and a 3-minute on-use spell `91219` absorbing 600 damage for 15 seconds (`SpellItemEnchantment` not used; native `SPELL_AURA_SCHOOL_ABSORPTION` 69). Its cooldown is stored in `item_template.spellcooldown_1=180000`.

- **Master NPC:** `90504` Nix Scrapspark / Nix Chispachatarra (Master Engineer / Maestro ingeniero), fixed spawn GUID `900104` on map `1` at `(-1331.5, 2674.0, 86.17)`, orientation `3.0`, display ID `6882`, neutral faction `35`, `npcflag=2`, `unit_flags=2`, `AI=PassiveAI`; row in `creature_template`, `creature_template_model`, `creature_template_locale` (esES) and `creature`.
- **Quest chain (`quest_template` / `quest_template_addon`):** breadcrumb `91112` offers at capital trainers `5518`, `3412` and ends at the master; tier trials `91113` and `91114` start and end at the master. `MinLevel`/`RequiredSkillID`/`RequiredSkillPoints` are `30/`202`/150` for breadcrumb and T1 and `45/`202`/225` for T2 (`PrevQuestID` chain breadcrumb → T1 → T2). Trials reward the tier pattern via `RewardItem1` and require the tier quest item via `RequiredItemId1`; all quests have English `quest_template` text and esES `quest_template_locale`, `quest_request_items_locale` and `quest_offer_reward_locale` text.
- **Quest titles:** `91112` The Scrap Workshop / El taller de chatarra; `91113` The Master Gear / El engranaje maestro; `91114` The Trogg Capacitor / El capacitor del trogg. The rebalance SQL sets the two capital trainer `creature_template.npcflag` rows to the absolute value `83` (gossip 1 + questgiver 2 + trainer 16 + profession trainer 64); `creature_queststarter` and `creature_questender` carry the exact relations.
- **Loot and DBC rows:** `creature_loot_template` rows `(7800, 93128)` and `(4854, 93129)` use `Chance=100`, `MinCount=1`, `MaxCount=1`, `Reference=0`, `QuestRequired=0`, `LootMode=1` and `GroupId=0`. `Item.dbc` receives `93124`–`93129`, `Spell.dbc` receives `91217`–`91219`, `SkillLineAbility.dbc` receives `31008`–`31009`; the SQL file contains matching `item_dbc`, `spell_dbc` and `skilllineability_dbc` overlays, and the four client MPQs are updated from the tracked DBCs.
- **Crafting reagents:** T1 uses `4375`×2, `4234`×3, `1529`×1; T2 uses `10559`×2, `10561`×1, `4389`×1, `7910`×1. All reagent IDs are existing base items; no new crafting material item is created.

## Ownership and files

Paths are relative to the repository root unless explicitly noted.

| Layer | Files / paths | Responsibility |
|---|---|---|
| World SQL | `data/sql/custom/db_world/classic_engineering_recipes.sql` | New crafted items, schematics, locales, item DBC overlay, recipe/use spells, SkillLineAbility rows, 2 scope enchantment overlays, trainer rows (103/109/626/627/628), 8 vendor schematics, 10 unbound boss schematic drops, repair-only creature template/model/locale |
| World SQL | `data/sql/custom/db_world/classic_engineering_rebalance.sql` | 29 existing `spell_dbc` recipe reagent/yield updates and 2 `item_template` cooldown-alignment updates |
| World manifest | `data/sql/custom/db_world/manifest.txt` | Registers both SQL files after Classic Alchemy |
| DBC / client assets | `dbc/Item.dbc`, `dbc/Spell.dbc`, `dbc/SkillLineAbility.dbc`, `dbc/SpellItemEnchantment.dbc` | Tracked server/client DBC resources aligned with SQL overlays |
| Client patches | `client_patches/regular_client/patch-Z.mpq`, `client_patches/hd_client/patch-Z.mpq` | Carry updated `Item.dbc`, `SkillLineAbility.dbc` and `SpellItemEnchantment.dbc` |
| Client patches | `client_patches/patch-enUS-Z.mpq`, `client_patches/patch-esES-Z.mpq` | Carry the canonical bilingual `Spell.dbc` with new and modified rows; byte-identical |
| Tooling | `scripts/agent/profession_specs/classic-engineering-1-300.json`, `scripts/agent/validate_profession_feature.py`, `scripts/tests/test_profession_validator.py` | Engineering spec and reusable validation for branch trainer abilities, scope enchantments, recipe visibility/unbound drops and existing updates |
| Documentation | `docs/project/features/classic-engineering-1-300.md`, `docs/project/CUSTOM-CONTENT.md`, `docs/project/components/custom-world-sql.md`, `docs/project/components/client-assets.md`, `docs/project/reference/profession-recipe-contract.md`, `docs/project/LEARNINGS.md`, indexes | Design, IDs, contracts and evidence |

## Identifier allocation

Follow [`../decisions/ADR-0008-custom-id-allocation-policy.md`](../decisions/ADR-0008-custom-id-allocation-policy.md).
Blocks are recorded in [`../CUSTOM-CONTENT.md`](../CUSTOM-CONTENT.md).

| Namespace | Block / IDs | Status | Evidence / contract |
|---|---|---|---|
| `item_template` / `Item.dbc` | reserved `92800`–`92899`; used `92800`–`92873` plus mastery `93124`–`93129` | active | 80 items: crafted `92800`–`92855` (`I001`–`I056`), schematics `92856`–`92873` (`I039`–`I056`), mastery crafted `93124`–`93125`, schematics `93126`–`93127` and quest items `93128`–`93129` |
| `spell_dbc` / `Spell.dbc` | reserved `91000`–`91099`; used `91000`–`91081` plus mastery block `91217`–`91219` | active | 85 new rows: 58 recipe spells (including `91217`–`91218`), 26 use spells `91056`–`91081` and mastery trinket use `91219` |
| `skilllineability_dbc` / `SkillLineAbility.dbc` | reserved `30800`–`30899`; used `30800`–`30855` plus mastery `31008`–`31009` | active | 58 recipe rows (skill `202`) |
| `spellitemenchantment_dbc` / `SpellItemEnchantment.dbc` | reserved `4200`–`4299`; used `4200`–`4201` | active | 2 scope enchantments (Fine Tuning +5, Blackwing +9 ranged crit) |
| `creature_template` / `creature_template_model` | reserved `90400`–`90499`; used `90400` | active | 1 repair-only Maintenance Automaton template and model link |
| `npc_vendor` | existing vendors `11536`, `12944`, `15179`, `14921`; schematics `92856`–`92861`, `92866`–`92867` | active | 8 new vendor rows; no new NPC IDs |
| `creature_loot_template` | bosses `8983`, `1853`, `10363`, `10997`, `11988`, `12057`, `14020`, `12017`, `15339`, `15348`; schematics `92862`–`92865`, `92868`–`92873` | active | 10 new schematic drop rows; no new creature spawns |
| `creature_loot_template` conditions | none | active | Boss-drop schematics are visible to all players and have no loot `conditions` |

New IDs follow the `Innn` key: crafted item `92800 + (nnn - 1)`, recipe
spell `91000 + (nnn - 1)`, SkillLineAbility `30800 + (nnn - 1)`, schematic
item `92856 + (nnn - 39)` for `I039`–`I056`; the 26 use spells occupy
`91056`–`91081` in key order of `USE_SPELL_ORDER` (`I002`, `I006`, `I008`,
`I010`, `I014`, `I016`, `I018`, `I020`, `I021`, `I022`, `I026`, `I027`,
`I029`, `I032`, `I035`, `I036`, `I037`, `I038`, `I041`, `I043`, `I048`,
`I049`, `I050`, `I052`, `I053`, `I054`).

Collision checks: `check_custom_id.py suggest/check` returned the candidate
blocks `92800`–`92899`, `91000`–`91099`, `30800`–`30899`, `4200`–`4299` and
`90400`–`90499`; review mentions existed only for unrelated namespaces
(`91010`–`91024` quest SQL, `30804`/`4234`/`4127` etc. in existing custom SQL,
and `90400` spell range text) and were inspected as non-colliding. Live
DEV/MySQL and module/upstream checks remain pending because no DEV database is
reachable in this host.

## Database contract

- World SQL files and manifest positions: `classic_engineering_recipes.sql`
  (item 35), `classic_engineering_rebalance.sql` (item 36), both after Classic
  Alchemy.
- `classic_engineering_recipes.sql` is transactional and idempotent for its
  owned data: it deletes only items `92800`–`92873`, locales, item DBC overlay
  rows, spells `91000`–`91081`, SLA rows `30800`–`30855`, enchantment rows
  `4200`–`4201`, trainer rows for `103/109/626/627/628` in `91000`–`91055`,
  its vendor/loot rows and its creature template/model/locale row `90400`
  before recreating them; it also clears legacy boss-schematic `conditions`
  rows left by earlier revisions.
- Required base tables/data: `item_template`, `item_template_locale`,
  `item_dbc`, `spell_dbc`, `skilllineability_dbc`,
  `spellitemenchantment_dbc`, `trainer_spell`, `npc_vendor`,
  `creature_loot_template`, `creature_template`,
  `creature_template_model`, `creature_template_locale`; Engineering skill line
  `202`; module common trainer templates `626`/`627`/`628` from
  `mod-individual-progression` plus base specialist templates `103`/`109`;
  base material item IDs, existing vendor IDs and boss entries above; base
  items `10518`, `18232`, `14337`/model display `14379`.
- `classic_engineering_rebalance.sql` applies absolute idempotent updates:
  - 29 existing `spell_dbc` recipe rows (reagent arrays + `EffectBasePoints_1`
    and `EffectDieSides_1`), seeded with `INSERT IGNORE` overlay rows;
  - 2 existing `item_template` rows (`10518` cooldown/category and `18232`
    category cooldown).
- **Rollback/removal:** delete the owned new rows/blocks listed above, restore
  tracked DBC and patch archives from the previous revision, and **restore the
  29 affected `spell_dbc` recipe rows and 2 affected `item_template` rows from
  backup or inverse SQL; mastery additionally affects 2 `creature_template`
  trainer rows (`5518`/`3412` `npcflag` 83/83)**. Deleting new IDs alone is insufficient; the golden
  rollback source is the pre-change base rows backup or inverse SQL for each
  affected ID. No base use spells are modified.
- No character-database migration, module or core patch is required beyond
  normal world SQL application and DBC/client deployment.
- Profession spec: `scripts/agent/profession_specs/classic-engineering-1-300.json`,
  validated with `scripts/agent/validate_profession_feature.py --spec <spec>`.

## DBC and client contract

| Asset / DBC | Records / rows | Server / client requirement | Evidence or deployment status |
|---|---|---|---|
| `Item.dbc` | 80 new rows `92800`–`92873` and `93124`–`93129` | Required on server and both root client patches | Present in tracked `dbc/Item.dbc` and both root patches; deployment unverified |
| `Spell.dbc` | 85 new rows `91000`–`91081` and `91217`–`91219`; 29 existing recipe rows receive reagent/yield updates | Required on server and client | Present in tracked bilingual `dbc/Spell.dbc` and both byte-identical locale patches; deployment unverified |
| `SkillLineAbility.dbc` | 58 new rows `30800`–`30855` and `31008`–`31009` (Engineering `202`) | Required on server and both root client patches | Present in tracked DBC and both root patches; deployment unverified |
| `SpellItemEnchantment.dbc` | 2 new rows `4200`–`4201` | Required on server and both root client patches | Present in tracked DBC and both root patches; deployment unverified |
| `spellitemenchantment_dbc` SQL overlay | 2 rows `4200`–`4201` | Server world-table overlay matching the DBC | Present in `classic_engineering_recipes.sql`; live application pending |
| Creature template SQL | 1 template `90400`, 1 model link, 1 esES locale | Server-only summon NPC (reuses existing model display `14379`) | Present in `classic_engineering_recipes.sql`; live application pending |

- Locale coverage: `item_template_locale` esES rows for all 80 new items;
  schematic names `Esquema: <nombre>` and descriptions
  `Te enseña a crear <nombre>.`; `Spell.dbc` enUS/esES names and descriptions
  for all 82 new spells; `SpellItemEnchantment.dbc` enUS/esES names for both
  scope enchantments; new Spanish strings are written only to real client
  slots `+0`/`+6` in tracked DBC and duplicated into positional `+6` and SQL
  labeled `*_Lang_esES` `+9` columns in overlays.
- Visual/UI assets: new items reuse existing item display IDs (base
  engineering/armor/weapon/ammo/potion/smoke-flare icons); scope items reuse
  display `7326`; schematics reuse `15274`; the Maintenance Automaton reuses
  the Field Repair Bot display `14379`; no new textures or models are added.
- Client patches: regular/HD root patches replaced `Item.dbc`,
  `SkillLineAbility.dbc` and `SpellItemEnchantment.dbc`; both locale patches
  replaced `Spell.dbc` and are byte-identical.
- Human deployment remains required for applying SQL to `acore_world`,
  synchronizing server `bin/dbc` files (`Item.dbc`, `Spell.dbc`,
  `SkillLineAbility.dbc`, `SpellItemEnchantment.dbc`) and distributing the
  four client patch archives; static repository checks cannot prove an
  installed server/client copy.

## Validation

Performed in this repository checkout:

- [x] ID collision checks with `python scripts/agent/check_custom_id.py`
  (`suggest`/`check` for `item_template` `92800`–`92899`, `spell_dbc`
  `91000`–`91099`, `skilllineability_dbc` `30800`–`30899`,
  `spellitemenchantment_dbc` `4200`–`4299`, `creature_template`
  `90400`–`90499`); reserved blocks recorded in `CUSTOM-CONTENT.md`.
- [x] `python scripts/agent/validate_profession_feature.py --spec
  scripts/agent/profession_specs/classic-engineering-1-300.json` passed after
  documenting the feature and updating the manifest/patches (counts, ranges,
  recipes/items, reagents, trainer sets and abilities, SLA thresholds,
  scope enchantments, recipe visibility/unbound drops, disenchant tiers, locale slots,
  overlay equality, existing-update scope/values and rollback docs, patch
  parity).
- [x] `python -m unittest discover -s scripts/tests -v` passed including the
  Engineering spec regression and negative tests for trainer ability, scope
  enchantment and recipe-drop policy mismatches.
- [x] `bash scripts/apply-db-world.sh --validate` passed via
  `C:\Program Files\Git\bin\bash.exe` with an LF-normalized manifest copy
  (this Windows checkout has CRLF) and both SQL files registered in
  `manifest.txt`.
- [x] Workbook cross-check: 56 new recipes/items, 18 schematics
  (8 vendor BoP + 10 unbound boss-drop rows, no loot conditions), 60 trainer
  rows, 74 items/locales/item-DBC rows, 82 new spells,
  56 SLA rows, 2 enchantment rows, 1 repair-only creature template, 29
  existing recipe updates, 2 existing item cooldown updates.
- [x] DBC round-trip checks: record counts, headers, string blocks, new and
  modified IDs in `Item.dbc` (+74), `Spell.dbc` (+82, 29 existing recipe rows
  updated), `SkillLineAbility.dbc` (+56), `SpellItemEnchantment.dbc` (+2);
  new Spanish strings verified in real client slots (`enUS`/`esES`) and SQL
  overlays duplicated into positional and labeled esES columns.
- [x] Client patch checks: `scripts/mpq_tool.py validate` passed for all four
  archives, `--expect-member` checks passed for `Item.dbc`,
  `SkillLineAbility.dbc`, `SpellItemEnchantment.dbc` and `Spell.dbc`, and
  locale patch `compare --byte-identical --fail-on-diff` passed.

### Mastery validation performed

- [x] `scripts/agent/validate_profession_feature.py --spec scripts/agent/profession_specs/classic-engineering-1-300.json` enforces the mastery contract: quality-4 BoP crafted items (ilvl 40/58, no RequiredSkill), BoP quest-reward patterns (`Flags=64`), BoP class-12 quest items, 100% boss loot rows, master NPC template/model/locale/spawn, quest skill/level/chain/relations, trainer `npcflag` updates, SLA `MinSkillLineRank` 150/225, English/Spanish localized texts, and Mastery-specific item/spell mechanics.
- [x] `python -m unittest discover -s scripts/tests -v` passed; `bash scripts/apply-db-world.sh --validate` passed; all four client MPQ archives validated and the two locale patches remained byte-identical.
- [ ] Live DEV application, server DBC deployment and in-game mastery checks remain pending human validation.


Pending human/live checks:

- [ ] Apply the world SQL manifest to `acore_world` twice and inspect rows and
  `worldserver` logs.
- [ ] Deploy updated server DBC files to `env/dist/bin/dbc` and test both
  regular and HD clients with `enUS`/`esES` patches.
- [ ] Verify in DEV: common trainers `626`/`627`/`628`, specialist trainers
  `103`/`109` with `ReqAbility1`; all 8 vendor schematics (reputation/price),
  all 10 unbound boss drops visible to all players with no loot conditions and
  branch learning restrictions preserved by `requiredspell`; no automatic
  discovery of `I039`–`I056`.
- [ ] In-game acceptance matrix: all 56 crafts, yields, material consumption,
  stats/armor/weapon damage, branch trinket gating, bomb shared cooldown and
  area max targets, trinket 120 s self cooldown and shared category behavior
  (`I036` bomb-category exception), filter absorb/replacement and
  potion lockout, scope application/binding/replacement, evacuation line
  shared cooldown/slow fall, beacon visuals/durations/cooldown, maintenance
  automaton repair-only behavior/cooldown, and all 29 adjusted recipe yields and
  reagent arrays.

## Deployment and update notes

- Required deployment order: apply the world manifest (or the two SQL files in
  listed order) while the server is stopped; deploy tracked server DBC files;
  distribute `patch-Z.mpq` (regular or HD) plus the matching locale patch
  (`patch-enUS-Z.mpq` or `patch-esES-Z.mpq`); start the worldserver.
- Dependencies likely to drift: base `Item.dbc`/`Spell.dbc`/
  `SkillLineAbility.dbc`/`SpellItemEnchantment.dbc`,
  `mod-individual-progression` Engineering templates `626`/`627`/`628` and
  their `professions.sql` regeneration plus `vanilla_item_changes.sql`
  (which overrides Parachute Cloak `10518` with a 30-min self cooldown), base
  specialist trainer `trainer_spell` rows `103`/`109`, existing vendor/boss
  entries, base material item IDs, `SpellCategory.dbc` categories
  `24`/`4`/`79`/`1141`/`1168`/`1193`/`1199`, and existing adjusted
  recipes/items. Reapply both SQL files after module updates.
- Removal/rollback: delete owned new rows/blocks, restore tracked DBC and
  patch archives from the previous revision, and restore the 29 affected base
  `spell_dbc` rows and 2 affected `item_template` rows from backup or inverse
  SQL. No module or core source patch is involved.
- Evidence labels: repository assets are TRACKED/static-validated; live
  database, client patch installation and in-game behavior remain UNKNOWN
  pending human validation.

## Limitations / debt

- **Module dependency:** common trainer rows target
  `mod-individual-progression` templates `626`/`627`/`628`; specialist rows
  target base templates `103`/`109`. Re-running the module's `professions.sql`
  resets the common trainer rows, and its `vanilla_item_changes.sql` overrides
  Parachute Cloak `10518` with a 30-min self cooldown; reapply both feature SQL
  files after module updates or `10518` silently reverts while keeping category
  `1199`.
- **Native-only simplifications:** delayed mine (`I014`), mechanical double
  damage (`I021`), per-impact armor ignore (`I052`), dynamic PvP slow/boss
  exclusion (`I032`), one-per-group signal cap, party-only automaton access,
  filter 120 s vs native 60 s potion category and 30-second trinket equip
  lockout are not implemented without a script/module; the corresponding base
  damage/effect, `SPELL_ATTR2_CANT_CRIT` bombs, shared cooldown categories and
  native repair/visibility behavior are implemented instead.
- **Visual reuse:** beacon/signal visuals reuse existing smoke-flare visuals
  (Rescue Light green, Rally Beacon white approximating gold); no bespoke
  artwork is introduced.
- Existing deployment gaps `DEBT-004` and `DEBT-007` still apply to server DBC
  and client patch parity; see [`../debt/REGISTER.md`](../debt/REGISTER.md).

## References

- [`../CUSTOM-CONTENT.md`](../CUSTOM-CONTENT.md)
- [`../reference/profession-recipe-contract.md`](../reference/profession-recipe-contract.md)
- [`../components/custom-world-sql.md`](../components/custom-world-sql.md)
- [`../components/client-assets.md`](../components/client-assets.md)
- [`data/sql/custom/db_world/classic_engineering_recipes.sql`](../../../data/sql/custom/db_world/classic_engineering_recipes.sql)
- [`data/sql/custom/db_world/classic_engineering_rebalance.sql`](../../../data/sql/custom/db_world/classic_engineering_rebalance.sql)
