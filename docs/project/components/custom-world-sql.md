# Project custom world SQL

## Boundary and installation

This document records the verified behavior of the project-owned SQL features.
`manifest.txt` is the authoritative, exact ordered inventory.
`apply-db-world.sh` validates the manifest before database access, streams the
listed files to `acore_world` in that order, stops at the first error, and does
not back up or make the batch atomic. `--validate` checks manifest coverage
without invoking MySQL.

These are project-owned data overlays, not module migrations. Run
`apply-db-world.sh --validate` before assuming the inventory is complete: a
`.sql` file that is not listed makes the installer refuse to touch the database
at all, which is the intended fail-closed behavior rather than a bug to work
around. Known inventory drift is tracked in [`../debt/REGISTER.md`](../debt/REGISTER.md).

Companion character-database migrations live under
`data/sql/custom/db_characters/` and are **not** in this manifest or applied by
`apply-db-world.sh`. Currently
`paladin_retribution_crusader_strike.sql` must be applied manually to
`acore_characters` with the worldserver stopped before starting a server that
loads the reworked Talent data; see its entry below and the feature document.

The current manifest order is:

1. `ground_riding_override.sql`
2. `increase_world_boe_drop_rate.sql`
3. `forsaken_paladin.sql`
4. `forsaken_paladin_quests.sql`
5. `orc_mage_troll_warlock.sql`
6. `raid_gear_vendor.sql`
7. `raid_gear_vendor_npc.sql`
8. `raid_gear_vendor_item.sql`
9. `raid_gear_vendor_loot.sql`
10. `dungeon_gear_vendor.sql`
11. `dungeon_gear_vendor_npc.sql`
12. `dungeon_gear_vendor_item.sql`
13. `dungeon_gear_vendor_loot.sql`
14. `rebalance_items.sql`
15. `remove_regular_mounts_ip_requisites.sql`
16. `spells_override.sql`
17. `single_minded_fury.sql`
18. `reagent_bank_npc.sql`
19. `rebalance_drop_rate.sql`
20. `transmog_currency_loot.sql`
21. `soul_shard_stacks.sql`
22. `cata_race_class_combos.sql`
23. `glyph_of_magical_rend.sql`
24. `paladin_retribution_crusader_strike.sql`
25. `classic_blacksmithing_recipes.sql`
26. `classic_blacksmithing_rebalance.sql`
27. `classic_jewelry_recipes.sql`
28. `classic_jewelry_rebalance.sql`
29. `classic_leatherworking_recipes.sql`
30. `classic_leatherworking_rebalance.sql`
31. `classic_tailoring_recipes.sql`
32. `classic_tailoring_rebalance.sql`
33. `classic_alchemy_recipes.sql`
34. `classic_alchemy_rebalance.sql`
35. `classic_engineering_recipes.sql`
36. `classic_engineering_rebalance.sql`
37. `classic_enchanting_recipes.sql`
38. `classic_enchanting_rebalance.sql`

The raid group is ordered by its verified object dependencies: curio item
definitions, vendor templates/spawns, vendor inventory, then curio loot.
The dungeon group follows the same dependency order: currency items, NPC
templates/spawns, vendor inventory, then currency loot. The dungeon NPC SQL
expects its external display ID and the vendor SQL requires ExtendedCost DBC
records on both server and client. `reagent_bank_npc.sql` is a post-module
customization of the module-owned NPC template `190012` and uses an existing
creature model as its source.
Historical Forsaken Paladin polish files cited by the earlier audit are not in
the current SQL inventory; `race_class_5_2.sql` has no current custom-SQL
successor or predecessor. Inspection `SELECT`s remain observational, not
validation gates.

All listed custom IDs, DBC records, and effective database state require
collision/availability checks; repository inspection cannot prove they exist in
a deployed database. The Transmog token customization is project-owned rather
than upstream module behavior; its current Git status is read from the
repository when it matters.

## Feature chains

- **Forsaken Paladin:** `forsaken_paladin.sql` is the sole baseline owner for
  Undead Paladin creation data, outfits, trainers, models, equipment, locales,
  addons, and the two fixed trainer spawns.
- **Forsaken Paladin quests:** `forsaken_paladin_quests.sql` follows the
  baseline and owns the custom class quests, quest locales, items, additive
  component loot/conditions/registrations, and the additive questgiver flag on
  the existing quest actors.
- **Orc Mage / Troll Warlock:** `orc_mage_troll_warlock.sql` owns the
  `playercreateinfo`, `playercreateinfo_action`, and `charstartoutfit_dbc`
  overlays for the two combinations, plus the race-mask updates that make the
  existing Troll Mage and Orc Warlock class quests available to the new races.
  It depends on the existing source outfit rows (`317`/`318` and `20`/`46`)
  being present.
- **Cataclysm race/class combos:** `cata_race_class_combos.sql` owns the
  creation data, action bars, and start outfits for Blood Elf Warrior,
  Night Elf Mage, Draenei Rogue, Tauren Priest, and Gnome Hunter, plus the
  race-mask update that lets Gnome Hunters take the Dwarf Hunter pet-taming
  chain. Start outfits are imported from the tracked client
  `dbc/CharStartOutfit.dbc` source IDs `161`/`162`, `75`/`76`, `187`/`188`,
  `109`/`110`, and `125`/`126` respectively.
- **Individual Progression overlay:** `ground_riding_override.sql` and
  `remove_regular_mounts_ip_requisites.sql` after Individual Progression mount
  SQL/data.
- **Raid curios/vendors:** `raid_gear_vendor.sql`, `raid_gear_vendor_npc.sql`,
  `raid_gear_vendor_item.sql`, then `raid_gear_vendor_loot.sql` (definitions
  before inventory and loot use).
- **Dungeon curios/vendors:** `dungeon_gear_vendor.sql`,
  `dungeon_gear_vendor_npc.sql`, `dungeon_gear_vendor_item.sql`, then
  `dungeon_gear_vendor_loot.sql`. The NPC templates must precede inventory use;
  currencies and NPC templates precede the final loot references.
- **Individual Progression overlay:** `remove_regular_mounts_ip_requisites.sql`
  removes module-installed conditions and must follow that module's mount data.
- **Independent changes:** `increase_world_boe_drop_rate.sql`,
  `rebalance_items.sql`, `spells_override.sql`, `single_minded_fury.sql`,
  `rebalance_drop_rate.sql`, `transmog_currency_loot.sql`,
  `soul_shard_stacks.sql`, `glyph_of_magical_rend.sql`, and
  `paladin_retribution_crusader_strike.sql`; verify current core/module source
  data first. `ground_riding_override.sql` also requires Individual
  Progression mount data as described below.
- **Module overlay:** `reagent_bank_npc.sql` requires the Reagent Bank module's
  NPC template `190012` and the source creature model to exist beforehand.
- **Core-patch overlay:** `glyph_of_magical_rend.sql` adds the custom
  `90051` glyph aura whose behavior is implemented by
  `patches/core/glyph-of-magical-rend.patch`; the SQL data alone installs the
  glyph item, recipe and DBC overlay rows but not the Rend immunity bypass.
- **Module overlay:** `paladin_retribution_crusader_strike.sql` binds spell
  `35395` to script `spell_pal_crusader_strike_improved` from
  `modules/mod-paladin-rework/`; the SQL installs talent/spell/script/trainer
  data but the debuff behavior requires that module built into the server.
- **Classic Blacksmithing 1–300:** `classic_blacksmithing_recipes.sql` owns
  new item/recipe/trainer/enhancement data plus 20 skill-300 endgame crafted
  items `92312`–`92329` and `92350`–`92351`, 20 plan items `92330`–`92349`,
  20 recipes `90325`–`90344` and their SLA rows `30312`–`30331`, 10 reputation
  vendor rows and 10 unbound boss-plan loot rows at 30–35%;
  `classic_blacksmithing_rebalance.sql` owns 76 existing item updates, 98
  existing recipe reagent updates and 1 `creature_template` vendor-flag update
  for Duke Hydraxis (`13278`). They have no ordering dependency on earlier
  custom SQL files; trainer rows target `mod-individual-progression` templates
  616/617/618 (reapply after module updates). SkillLineAbility uses the shared
  `+10/+30` curve clamped to the classic 300 cap. The epic ladder is 66/68/72/
  74/78/80 (P1/P4/P5 AQ20/P3/P5 AQ40/P6). No core patch is required.
- **Classic Jewelry 1–300:** `classic_jewelry_recipes.sql` owns 74 crafted
  items, 21 design recipe items, recipe/SLA/DBC overlay data, 86 trainer rows
  (tiers 111/112/113: 12/21/53 recipes), faction vendor rows and Molten Core
  boss recipe drops (unbound, visible to all players);
  `classic_jewelry_rebalance.sql` owns 28 existing item fixed-stat updates and
  38 existing recipe reagent updates. They follow Blacksmithing and have no
  ordering dependency on earlier custom SQL files; no module or core patch is
  required (Jewelcrafting trainer IDs 111/112/113 are not remapped by
  `mod-individual-progression`).
- **Classic Leatherworking 1–300:** `classic_leatherworking_recipes.sql` owns
  77 crafted items, 25 pattern recipe items, recipe/use spell/SLA/DBC overlay
  data, 8 permanent leg reinforcement enchantments, module trainer rows
  631/632/633, faction vendor pattern rows and 15 dungeon/raid boss pattern
  drops; `classic_leatherworking_rebalance.sql` owns 80 existing item fixed-stat/
  required-level updates and 37 existing recipe reagent updates. They follow
  Classic Jewelry and have no ordering dependency on earlier custom SQL files;
  trainer rows depend on `mod-individual-progression` `professions.sql` (reapply
  after module updates) and no core patch is required. The expansion uses item
  block `93000`–`93005` (`P075`–`P077`) and keeps the 66/68/72/74/78/80 P1–P6
  epic ladder (15 epics, all BoE). The permanent reinforcement garment gate
  is intentionally relaxed to the native `Spell.BaseLevel` check against the
  target's `RequiredLevel` (fallback `ItemLevel`) capped at 60, so true iLvl
  gating is not implemented.
- **Classic Tailoring 1–300:** `classic_tailoring_recipes.sql` owns 69 crafted
  items (52 cloth equipment pieces, 8 profession bags and 9 permanent leg
  spellthreads), 28 pattern recipe items, recipe/use spell/SLA/DBC overlay
  data, 9 permanent leg spellthread enchantments, 63 non-specialization module
  trainer rows (636/637/638), 22 vendor pattern rows and 6 boss pattern drop
  rows; `classic_tailoring_rebalance.sql` owns 67 existing item fixed-stat
  updates and 33 existing recipe reagent updates. They follow Classic
  Leatherworking and have no ordering dependency on earlier custom SQL files;
  trainer rows depend on `mod-individual-progression` `professions.sql`
  (reapply after module updates) and no core patch is required. The
  spellthread garment gate uses the native `Spell.BaseLevel` check against the
  target's `RequiredLevel` (fallback `ItemLevel`) and the SkillLineAbility
  thresholds are clamped at 300 (both documented deviations from the workbook).
  The 15 epic pieces (`S038`–`S042`, `S060`–`S069`) are all BoE, follow the same
  66/68/72/74/78/80 P1–P6 item-level ladder as Leatherworking and
  Blacksmithing, and have no Tailoring equip requirement; `S060` adds the P1
  slot, `S039`/`S040`/`S042` are rescaled to 74/72/80 and `S061`–`S069` fill
  the remaining phase slots with 3 vendor and 6 boss-drop patterns.
- **Classic Alchemy 1–300:** `classic_alchemy_recipes.sql` owns 57 crafted
  consumables, 18 formula recipe items, recipe/use spell/SLA/DBC overlay data,
  132 new spell rows (57 recipes, 57 use spells and 18 private use-spell clones
  for adjusted existing items), 50
  native `spell_group` battle/guardian/flask memberships, 60
  non-specialization module trainer rows (611/612/613), 7 vendor formula rows
  and 11 boss formula drops; `classic_alchemy_rebalance.sql` owns 33 existing
  recipe reagent/yield updates, 19 existing `item_template` updates (18 item
  repoints to private use-spell clones plus `3830` `RequiredSkillRank=140`),
  33 existing `skilllineability_dbc` minimum-skill updates and 15
  `trainer_spell` requirement updates. They follow Classic Tailoring and have
  no ordering dependency on earlier custom SQL files; trainer and requirement
  rows depend on `mod-individual-progression` `professions.sql` (reapply after
  module updates) and no core patch is required. Battle/guardian/flask
  exclusivity uses base `spell_group` groups 1/2; potion cooldown/lockout and
  recipe visibility use native core behavior, and shared base use spells are
  not mutated.
- **Classic Engineering 1–300:** `classic_engineering_recipes.sql` owns 56
  crafted items, 18 schematic recipe items, recipe/use spell/SLA/DBC overlay
  data, 2 scope enchantments, 60 trainer rows (common module templates
  626/627/628 plus base specialist templates 103 Goblin/109 Gnomish), 8 vendor
  schematic rows, 10 unbound boss schematic drops without loot conditions, and the
  repair-only summon template `90400`; `classic_engineering_rebalance.sql`
  owns 29 existing recipe reagent/yield updates and 2 existing item cooldown
  updates (`10518`/`18232`). They follow Classic Alchemy and have no ordering
  dependency on earlier custom SQL files; common trainer rows depend on
  `mod-individual-progression` `professions.sql`, and `10518` is overridden by
  that module's `vanilla_item_changes.sql` (reapply Engineering SQL after
  module updates); no core patch is required. Specialization gates use native
  `ReqAbility1`/`requiredspell`, shared cooldowns use native item
  spell categories, and deliberate workbook simplifications are documented in
  the feature contract.
- **Classic Enchanting 1–300:** `classic_enchanting_recipes.sql` owns 48 new
  enchantment recipe spells (effect `53`), 48 scroll items, 29 formula items
  (`N31`–`N48` plus 11 recovery formulas for existing skill-300 spells), 62
  `SpellItemEnchantment` rows (48 new + 14 private clones), 3 hidden school
  power aura spells, 48 SLA rows, 49 cumulative module trainer rows
  (`621`/`622`/`623`), 12 vendor formula rows and 17 unbound boss formula
  drops (visible to all players, without `conditions`);
  `classic_enchanting_rebalance.sql`
  owns 40 existing enchantment spell updates (final reagents, `BaseLevel`, 14
  private clone repoints and 15 localized descriptions) and 40 existing SLA
  minimum-skill updates. They follow Classic Engineering and have no ordering
  dependency on earlier custom SQL files; trainer rows depend on
  `mod-individual-progression` `professions.sql` (reapply after module
  updates) and no core patch is required. Existing item rows and existing
  `trainer_spell` rows are not mutated by the rebalance SQL.

## Shared profession mastery block (all seven profession files)

All seven `classic_*_recipes.sql` files contain an appended, transactional
`-- BEGIN PROFESSION MASTERY` block inside the existing transaction. It reuses
the existing manifest positions (no new SQL files are registered) and owns:

- **Shared reserved ID blocks:** items `93104`–`93169` (26 quality-4 BoP
  crafted items — 14 armor pieces plus the pre-existing non-weapon crafts —,
  26 BoP quest-reward patterns with `Flags=64`, 14 BoP class-12 quest items with
  `maxcount=1` and `SellPrice=0`; `93100`–`93103` retired and not reused),
  spell rows `91204`–`91240` (26 create-item recipes, 11 native proc/use/effect
  spells; `91200`–`91203` retired), SkillLineAbility `31002`–`31027` (minimum
  skill 150/225; `31000`–`31001` retired) and mastery
  `spellitemenchantment_dbc` rows `4400`–`4401`.
- **Per-profession ownership:** Blacksmithing `93104`–`93105` and
  `93142`–`93153`/`91227`–`91232`/`31014`–`31019`, Leatherworking
  `93106`–`93111` and `93154`–`93161`/`91204`–`91207` and `91233`–`91236`/
  `31002`–`31003` and `31020`–`31023`, Tailoring `93112`–`93117` and
  `93162`–`93169`/`91208`–`91211` and `91237`–`91240`/`31004`–`31005` and
  `31024`–`31027`, Alchemy `93118`–`93123`/`91212`–`91216`/`31006`–`31007`,
  Engineering `93124`–`93129`/`91217`–`91219`/`31008`–`31009`, Jewelry
  `93130`–`93135`/`91220`–`91222`/`31010`–`31011` and Enchanting
  `93136`–`93141`/`91223`–`91226`/`31012`–`31013` plus enchantments
  `4400`–`4401`. Mastery tier trials grant **every** pattern of the tier as
  fixed `RewardItem1..3` rewards (quantity 1, no `RewardChoiceItemID*`).
- **Per-profession SQL tables:** the block deletes only its owned items,
  locales, item DBC overlay, new spell/SLA rows, its mastery loot rows
  (`creature_loot_template` at `Chance=100`, `QuestRequired=0`, `Reference=0`,
  `LootMode=1`, one copy) and its own master/spawn/quest rows before recreating
  them. It creates one neutral master `creature_template`/model/locale row and
  one fixed-guid `creature` spawn (`90500`/`900100` Blacksmithing,
  `90501`/`900101` Leatherworking, `90502`/`900102` Tailoring,
  `90503`/`900103` Alchemy, `90504`/`900104` Engineering, `90505`/`900105`
  Jewelry, `90506`/`900106` Enchanting), 3 quests (`91100`–`91120`: one
  breadcrumb from two capital trainers plus tier-1/tier-2 master trials),
  `quest_template`/`quest_template_addon`/locales, request/reward texts,
  `creature_queststarter` (4 rows) and `creature_questender` (3 rows).
- **Additional data:** Alchemy adds 3 `spell_group` rows (elixir group 2;
  flask groups 1 and 2). Enchanting adds the two weapon-enhancement rows
  `4400` (temporary oil, `Flags=0`) and `4401` (permanent scroll, `Flags=1`,
  `MinLevel=45`) plus its use spells `91225`/`91226`.
- **Trainer questgiver flags:** every `classic_*_rebalance.sql` ends with the
  two absolute `creature_template.npcflag` updates for its breadcrumb trainers,
  all set to `83` (`5511`, `10266`, `5564`, `5811`, `1300`, `3363`, `5499`,
  `3347`, `5518`, `3412`, `1317`, `3345`, `19778`, `19775`). `83` is
  gossip `1` + questgiver `2` + trainer `16` + profession trainer `64`; it
  preserves/restores trainer interaction for base templates that may be `1`,
  `3`, `81` or `83`, and adds the questgiver bit. Blacksmithing therefore has
  three `creature_template` updates total (including existing Duke Hydraxis
  `13278`=131). Validate these absolute flags against the live base world
  before assuming they cover any later module override.


## Per-file manifest

### `forsaken_paladin.sql`

- **Verified purpose/tables:** creates Undead Paladin `playercreateinfo` and
  action rows, start outfits `9000`/`9001`, trainers `90210`/`90211`, their
  models/equipment/default trainer/locales, kneeling addons, and fixed spawns
  `5300690` Abraham West (Brill) and `5300691` Pancratius Ward (Deathknell).
- **Dependencies/assumptions:** source templates `2129`/`2123`, trainer IDs
  `4`/`6`, project-owned entries/GUIDs/outfits, and the current creature schema
  where the authoritative template field is `id`.
- **Rerun/update safety:** a transaction deletes and recreates only its owned
  creation rows, outfits, template rows, and fixed entry/GUID spawn pairs;
  explicit column lists avoid schema-order-dependent cloning.
- **Verification:** apply twice; query creation rows/outfits, exact spawn and
  trainer mapping counts, templates/models/equipment/locales/addons, then
  inspect trainer spell lists in game.

### `forsaken_paladin_quests.sql`

- **Verified purpose/tables:** creates the Undead Paladin Redemption quests
  `91010`–`91016`, level-20 weapon quests `91020`–`91024`, custom items
  `92060`–`92064`, enUS/esES text, quest relations, and additive component loot
  for Agamand Weapon Rack `105172`, Rot Hides, Thule Ravenclaw, and Syndicate
  Watchmen.
- **Dependencies/assumptions:** `forsaken_paladin.sql` supplies trainers
  `90210`/`90211`; existing actors `2307`/`4605` and source loot IDs remain
  valid. The script bitwise-adds NPC questgiver flag `2` without removing their
  existing services.
- **Rerun/update safety:** a transaction deletes only its exact quest, item,
  locale, loot, condition, and registration keys before recreation. It leaves
  canonical loot untouched.
- **Verification:** apply twice; check counts/fields for quests, locales, exact
  loot conditions and registrations, then restart and perform the documented
  human in-game chain and group-loot QA.

### `orc_mage_troll_warlock.sql`

- **Verified purpose/tables:** creates Orc Mage (`2`/`8`) and Troll Warlock
  (`8`/`9`) `playercreateinfo` and action rows, start outfits `9002`/`9003` and
  `9004`/`9005`, and extends the existing Troll Mage quest `3086` and Orc
  Warlock quests `3090`, `1506`, `1501`, `1504`, `10790` to the new races via
  guarded race-mask updates.
- **Dependencies/assumptions:** the source `charstartoutfit_dbc` rows
  `317`/`318` (Troll Mage) and `20`/`46` (Orc Warlock) exist; project-owned
  outfit IDs `9002`–`9005` are unused; the targeted quest race/class masks are
  correct before the update.
- **Rerun/update safety:** a transaction deletes and recreates only its owned
  creation/action/outfit rows, and the quest updates are guarded bitwise ORs
  that are idempotent. Source outfit rows are read but not modified.
- **Verification:** apply twice; query the four outfit rows, the two
  `playercreateinfo` rows, the action bars, and the updated quest race masks,
  then restart and inspect the server log for player-create/outfit errors.

### `cata_race_class_combos.sql`

- **Verified purpose/tables:** creates `playercreateinfo`,
  `playercreateinfo_action`, `charstartoutfit_dbc`, `playercreateinfo_skills`,
  and `skillraceclassinfo_dbc` rows for Blood Elf Warrior (`10`/`1`),
  Night Elf Mage (`4`/`8`), Draenei Rogue (`11`/`4`), Tauren Priest
  (`6`/`5`), and Gnome Hunter (`7`/`3`). Also extends the Dwarf Hunter quest
  chain `3108`, `6074`–`6076`, `6064`, `6084`–`6086` to allow Gnomes via
  guarded race-mask OR.
- **Dependencies/assumptions:** the tracked Cataclysm client
  `dbc/CharStartOutfit.dbc` contains the source outfit records
  `161`/`162` (Blood Elf Warrior), `75`/`76` (Night Elf Mage),
  `187`/`188` (Draenei Rogue), `109`/`110` (Tauren Priest), and
  `125`/`126` (Gnome Hunter); project-owned outfit IDs `9006`–`9015`
  and `skillraceclassinfo_dbc` IDs `200000`–`200001` are unused.
- **Rerun/update safety:** a transaction deletes and recreates only its owned
  creation/action/outfit/skill rows; quest updates are guarded bitwise ORs and
  are idempotent.
- **Verification:** apply twice; query the ten outfit rows, the five
  `playercreateinfo` rows, action bars, skill rows, and updated quest race
  masks; restart and confirm `Loaded 70 Player Create Definitions`; create and
  log in with each new combination.

### `ground_riding_override.sql`

- **Verified purpose/tables:** sets apprentice/journeyman riding spells
  `33388`/`33391` to levels 30/60 and changes matching ground mount
  `item_template` requirements.
- **Dependencies/assumptions:** Individual Progression
  `mounts_and_riding.sql`; item class/subclass/skill semantics and explicit
  item-speed lists remain current.
- **Rerun/update safety:** guarded absolute assignments are value-idempotent
  but not reversible. Broad metadata updates can affect future mounts; a module
  update can restore values. This file must run after the module's data.
- **Verification:** compare module/current mount lists and trainer spells;
  query targeted mounts and test 30/60 training and representative exceptions.

### `remove_regular_mounts_ip_requisites.sql`

- **Verified purpose/tables:** deletes Individual Progression WotLK conditions
  from mount items `46099`, `46100`, `46308`, and `47101` in `conditions`.
- **Dependencies/assumptions:** module mount SQL installed those exact
  condition-key dimensions and condition type `8`; correct selected database
  (the file has no `USE`).
- **Rerun/update safety:** transactional and deletion-idempotent, but could
  remove a future unrelated row with the same key. Must run after Individual
  Progression data and again after a module update that restores it.
- **Verification:** compare exact rows to current module SQL, query before/after,
  and inspect vendor visibility at relevant progression states.

### `raid_gear_vendor.sql`

- **Verified purpose/tables:** creates curio items `90002`–`90005` and locales
  by cloning item `29434`; affects `item_template` and `item_template_locale`.
- **Dependencies/assumptions:** source item, display IDs `21583`/`19502`/`34143`/
  `35350`, unused IDs, and current item schema compatible with `SELECT *`.
- **Rerun/update safety:** transactionally delete/recreates target items; absent
  source item leaves no recreated item while locale insertion still occurs.
  This is required before curio loot and should precede vendor inventory use.
- **Verification:** check source/display availability and final item flags,
  stack/bonding/locales; loot, stack, and vendor-sell each item in game.

### `raid_gear_vendor_npc.sql`

- **Verified purpose/tables:** creates Dark Rider vendors `90200`–`90203`, model
  data, localized templates/text/menu/options, and spawns `900000`–`900003`;
  affects creature, gossip, text, locale, and spawn tables.
- **Dependencies/assumptions:** client/server CreatureDisplayInfo `90100`,
  reserved entries/GUIDs/text IDs `92000`–`92003`, valid map coordinates, and
  vendor inventory supplied separately.
- **Rerun/update safety:** delete/reinsert is intended idempotence but commits
  three separate transactions, so partial install is possible. DBC/client patch
  mismatch can make functioning NPCs invisible.
- **Verification:** collision and DBC checks; query templates/flags/menus/spawns
  and vendor rows; verify rendering, Spanish text, gossip, and vendor UI.

### `raid_gear_vendor_item.sql`

- **Verified purpose/tables:** populates vendors `90200`–`90203` in `npc_vendor`
  with raid gear and the specific ExtendedCost IDs recorded in
  `../CUSTOM-CONTENT.md#ids-propios`.
- **Dependencies/assumptions:** vendor entries, all item templates and
  client/server extended-cost records exist; entries are reserved for this
  catalog.
- **Rerun/update safety:** transactional full delete/reinsert is idempotent for
  this catalog but removes any other inventory on those entries. Static catalogs
  and costs can go stale.
- **Verification:** validate unique slots and all item/cost IDs, count rows by
  vendor, and attempt representative correct/incorrect-currency purchases.

### `raid_gear_vendor_loot.sql`

- **Verified purpose/tables:** gives curios guaranteed creature/chest drops and
  sets item flag `2048`; affects `item_template`, `creature_loot_template`, and
  `gameobject_loot_template`.
- **Dependencies/assumptions:** curio definitions, ordinary raid loot IDs, and
  Individual Progression Naxx40 entries `351000`–`351036`/chest `361000` with
  current loot references. Core source verifies flag `2048` enables individual
  `freeforall` loot behavior.
- **Rerun/update safety:** matching curio rows are replace-idempotent but absent
  targets are silently skipped. Module changes to Naxx data can invalidate it.
- **Open question:** comments claim currency-bag behavior, while item creation
  sets `BagFamily = 0`; multi-drop is verified but that extra claim is not.
- **Verification:** run missing-boss queries and exact loot/count checks, then
  group-test bosses and both special chests.

### `dungeon_gear_vendor.sql`

- **Verified purpose/tables:** creates dungeon currencies `90010`–`90035` and
  their locales by cloning item `29434` through a temporary table; affects
  `item_template` and `item_template_locale`.
- **Dependencies/assumptions:** source item and display IDs, unused target IDs
  and current item schema compatible with `SELECT *`; the 26 routes map to the
  currency IDs listed in `../CUSTOM-CONTENT.md`.
- **Rerun/update safety:** transactionally deletes and recreates only the owned
  currency templates; reapplying restores the intended custom values. Currencies
  must exist before the NPC inventory and loot files reference them.
- **Verification:** apply twice; query all 26 currency rows, flags, stack size,
  locales and display IDs; pair with the vendor purchase checks below.

### `dungeon_gear_vendor_npc.sql`

- **Verified purpose/tables:** creates the 26 Dark Rider templates
  `90300`–`90325`, model records, localized names/titles and dialogue/menu IDs
  `92100`–`92125`, and fixed spawns `900010`–`900035` on exterior maps near the
  dungeon entrances.
- **Dependencies/assumptions:** client/server display `90100` and valid
  server/client `ItemExtendedCost` data for purchases. NPC IDs, spawn GUIDs,
  text IDs and positions are project-owned; see
  [`../features/gear-vendors.md`](../features/gear-vendors.md).
- **Rerun/update safety:** deletes only its owned NPC/text/spawn rows before
  recreation. Position edits must be kept deliberate because reapplying the
  SQL restores the positions declared in the file.
- **Verification:** collision/DBC checks; query templates, models, menus and
  spawns; complete the `.go creature` placement and interaction checklist in
  `../features/gear-vendors.md`.

### `dungeon_gear_vendor_item.sql`

- **Verified purpose/tables:** replaces the `npc_vendor` catalogs for
  `90300`–`90325` with 928 rows, using dungeon currencies and
  `ItemExtendedCost` records `97010`–`97035` plus `99035` for the Deathcharger's
  Reins exception.
- **Dependencies/assumptions:** currencies, NPC templates and matching
  DBC/client cost records exist; the SQL creates inventories only and does not
  create DBC rows. The 150-item vendor display limit is respected per catalog.
- **Rerun/update safety:** transactional full delete/reinsert is idempotent for
  the project catalogs but removes any other inventory added to those vendor
  entries. Reapplying can overwrite manual catalog edits.
- **Verification:** validate slots, item/cost IDs and row counts per vendor;
  test representative purchases with correct and incorrect currencies.

### `dungeon_gear_vendor_loot.sql`

- **Verified purpose/tables:** sets item flag `2048` and adds one dungeon curio
  per eligible player from the designated final boss of each of the 26 routes
  at 100 % with fixed quantity 1.
- **Dependencies/assumptions:** currency definitions, ordinary boss loot IDs
  and shared loot tables are present. Missing loot tables/IDs cause the reward
  query to skip that route and report a diagnostic; the file does not create
  creature templates or loot IDs.
- **Rerun/update safety:** replaces only project curio drops and is idempotent;
  re-check after core/Individual Progression updates or loot-table changes.
- **Verification:** inspect missing-boss diagnostics, exact loot rows and counts,
  then group-test final-boss loot and representative vendor purchases.

### `increase_world_boe_drop_rate.sql`

- **Verified purpose/tables:** multiplies selected Vanilla/TBC/WotLK green/blue/
  purple `reference_loot_template` chances by five (cap 100) from an embedded
  base-chance snapshot and temporary `_boe_base_chances` table.
- **Dependencies/assumptions:** MySQL temporary-table/`LEAST` support and the
  2,500-plus embedded tuples/comments still match current base data.
- **Rerun/update safety:** deterministic/value-idempotent from its snapshot,
  but intentionally overwrites matching current values and silently skips rows
  whose references/comments changed. Snapshot drift is the primary risk.
- **Verification:** compare every snapshot tuple/comment to current base SQL;
  query missing/mismatched rows and use a large-sample loot test only for
  statistical confirmation.

### `rebalance_items.sql`

- **Verified purpose/tables:** assigns `stat_type3 = 3`, `stat_value3 = 11` to
  item IDs `6975`–`6977`, and sets quality `3`, item level `48`,
  `stat_value1 = 8` and `stat_value3 = 5` on Ethereal Talisman `4430` in
  `item_template`.
- **Dependencies/assumptions:** target rows exist and stat type `3` is still the
  intended stat. It has no module dependency.
- **Rerun/update safety:** absolute value assignments are idempotent but
  overwrite other item changes; no transaction or `USE` makes session/database
  selection an operational hazard.
- **Verification:** resolve current item names/stats, query all fields before/
  after, and inspect/equip in game if the change is player-visible.

### `spells_override.sql`

- **Verified purpose/tables:** inserts/updates 15 weapon-specialization spell
  rows in `spell_dbc`, setting `EquippedItemSubclass = 42483` and updating the
  enUS and esES names/descriptions for axes/polearms, maces and swords.
- **Dependencies/assumptions:** canonical spell rows exist; the broad weapon
  mask and the intended proc/conditions remain compatible with the current core.
- **Rerun/update safety:** `INSERT IGNORE` preserves a pre-existing row and the
  explicit updates do not restore every field; recheck after upstream spell
  data changes. The explicit field updates cover both enUS and esES names and
  descriptions, but not every column of a pre-existing row.
- **Verification:** query all 15 rows and the subclass mask; test weapon
  combinations and procs in game.

### `single_minded_fury.sql`

- **Verified purpose/tables:** defines talent `3000` in `talent_dbc`, passive
  marker spell `90000`, hidden +20 % physical-damage aura `90001` in `spell_dbc`
  and their enUS/esES strings.
- **Dependencies/assumptions:** `mod-warrior-rework` implements the dual
  one-handed weapon condition and aura application; matching client DBC rows
  must be present. The SQL does not enforce the condition or mutually exclude
  Titan's Grip by itself.
- **Rerun/update safety:** transactional delete/recreate of the owned talent and
  spell rows is idempotent; revalidate the module and DBC rows together.
- **Verification:** query talent `3000` and spells `90000`/`90001`; test with
  dual one-handed weapons, two-handed weapons and no talent in game.

### `reagent_bank_npc.sql`

- **Verified purpose/tables:** customizes module-owned NPC template `190012`
  as Rizzik Copperstash / Rizzik Guardacobre, copies the goblin model from
  `2625`, adds esES/esMX locale rows and inserts project spawns in eight faction
  capitals while preserving existing module spawns.
- **Dependencies/assumptions:** the Reagent Bank Account module and NPC
  `190012` plus source model `2625` exist; the current creature template schema
  is used. Project spawns use auto-generated GUIDs and are identified by their
  `Comment` values.
- **Rerun/update safety:** deletes only project spawns whose comments match its
  eight names, then reinserts them; module spawns are preserved. Reapplying
  overwrites name/model/localization changes on `190012`.
- **Verification:** query template, locale and model rows and the eight project
  spawns; verify in-game interaction in both regular and HD clients.

### `rebalance_drop_rate.sql`

- **Verified purpose/tables:** sets the chance of item `6184` in loot table
  `1088` to `70.0`.
- **Dependencies/assumptions:** the target row already exists and the loot
  table is still the intended one; the file neither creates a missing row nor
  resolves a creature loot ID dynamically.
- **Rerun/update safety:** absolute assignment is value-idempotent but can
  overwrite later balancing; no transaction or `USE`.
- **Verification:** query the exact loot row and confirm the 70 % value;
  validate only with a statistically meaningful sample if testing in game.

### `transmog_currency_loot.sql`

- **Verified purpose/tables:** project-specific customization creates
  Transmogrification Mark `90001`, Spanish locale, and guaranteed selected
  level-60-era boss loot; affects `item_template`, locale, and creature loot.
- **Dependencies/assumptions:** reserved item ID; current boss templates with
  nonzero `lootid`; MySQL 8.0.19+ `INSERT ... AS ... ON DUPLICATE KEY UPDATE`;
  and
  Transmog runtime configuration explicitly consuming `90001` if it is intended
  as a charge. Core multi-drop behavior is verified for its item flag.
- **Rerun/update safety:** item/locale upserts and targeted loot replacement are
  idempotent, but missing boss/loot sources are silently skipped and current
  item/loot metadata is overwritten. It is integration data, not Transmog
  upstream behavior.
- **Portability:** row aliases after `VALUES` are documented MySQL 8.0.19+
  syntax and are not documented by MariaDB, which documents `VALUES(column)`
  instead. Treat MariaDB deployment as unsupported until exact-version testing
  proves otherwise.
- **Open question:** it targets normal Kel'Thuzad `15990`; Individual
  Progression Naxx40 uses custom `351019`. Intent for IP Naxx40 token rewards is
  unresolved.
- **Verification:** confirm MySQL syntax and entry-to-loot-ID mapping; query all
  drops and item flags/locales; group-test representative bosses and token use.

### `soul_shard_stacks.sql`

- **Verified purpose/tables:** sets `item_template.stackable = 10` and
  `item_template.maxcount = 40` for Soul Shard `6265`.
- **Dependencies/assumptions:** Soul Shard `6265` exists in `item_template` with
  the expected base values (`stackable = 1`, `maxcount = 32`).
- **Rerun/update safety:** guarded `UPDATE` statements are idempotent; each only
  changes the row when the current value matches the base value.
- **Verification:** query `item_template` for `entry = 6265`; confirm
  `stackable = 10` and `maxcount = 40`; test looting/creating shards in-game.

### `glyph_of_magical_rend.sql`

- **Verified purpose/tables:** creates the Warrior minor glyph item `90050`
  (cloned from canonical minor glyph item `43395`), esES locale name
  `Glifo de Desgarro mágico`, spell definitions `90051` (passive marker aura),
  `90052` (`SPELL_EFFECT_APPLY_GLYPH`) and `90053` (Inscription recipe creating
  `90050`), server DBC overlay rows in `glyphproperties_dbc` (`9000`),
  `skilllineability_dbc` (`30000`) and `item_dbc` (`90050`), and Inscription
  `trainer_spell` rows copied from canonical recipe `57156` with
  `ReqSkillRank=290`, `ReqSkillLine=773`, `MoneyCost=19000`.
- **Dependencies/assumptions:** canonical minor Warrior glyph item `43395`
  and canonical Inscription glyph recipe `57156` (whose trainer ids 119/120/121
  are copied) exist in `acore_world`; `spell_dbc`, `glyphproperties_dbc`,
  `skilllineability_dbc`, `item_dbc`, `item_template_locale` and
  `trainer_spell` tables exist; canonical glyph templates `58367`, `58399`,
  `57156` still match the generated spell rows. The behavior depends on
  `patches/core/glyph-of-magical-rend.patch` and the matching client DBC rows
  in `Item.dbc`, `GlyphProperties.dbc`, `SkillLineAbility.dbc` and localized
  `Spell.dbc`.
- **Rerun/update safety:** a transaction deletes/recreates only the owned
  `spell_dbc`, `glyphproperties_dbc`, `skilllineability_dbc`, `item_dbc`,
  `item_template`, `item_template_locale` and `trainer_spell` rows for this
  glyph. The temporary item clone table avoids hardcoding the `item_template`
  schema. Recipe `trainer_spell` rows are derived from canonical recipe `57156`;
  if the live DB lacks that canonical trainer data the recipe insert silently
  affects zero trainers.
- **Verification:** apply twice; query `spell_dbc` IDs `90051`–`90053`,
  `glyphproperties_dbc` ID `9000`, `skilllineability_dbc` ID `30000`,
  `item_dbc`/`item_template`/`item_template_locale` ID `90050`,
  `trainer_spell` rows for `90053` with `ReqSkillLine=773` and
  `ReqSkillRank=290`, then rebuild/restart and perform the in-game item,
  recipe-learn, glyph-apply and Rend-vs-bleed-immune acceptance matrix.

### `paladin_retribution_crusader_strike.sql`

- **Verified purpose/tables:** replaces Retribution talent `1823` row with
  `SpellRank_1 = 90060` in `talent_dbc`; defines full `spell_dbc` rows for
  `90060` (Improved Crusader Strike passive talent marker) and `90061`
  (`+5%` Holy damage taken, 10 s, max 2 stacks), and overrides canonical
  Crusader Strike `35395` with `BaseLevel=6`/`SpellLevel=6`; binds `35395` to
  script `spell_pal_crusader_strike_improved` in `spell_script_names`; copies
  `trainer_spell` rows for `35395` from canonical level-6 Paladin spell `498`
  with `ReqLevel=6` and `MoneyCost=100`.
- **Dependencies/assumptions:** canonical Paladin level-6 trainer rows for
  spell `498` exist and include the intended trainer IDs (3/4/5/6 in the
  baseline data); the world DB has `talent_dbc`, `spell_dbc`,
  `spell_script_names` and `trainer_spell`; `modules/mod-paladin-rework` is
  installed and compiled; client patches contain `90060`/`90061` and talent
  row `1823` targeting `90060`. The debuff stacking/refresh relies on the
  core's `CumulativeAura/StackAmount=2` aura behavior.
- **Mandatory character DB migration:** the companion
  `data/sql/custom/db_characters/paladin_retribution_crusader_strike.sql`
  must be applied manually to `acore_characters` while the worldserver is
  stopped and before the new server starts. It converts existing
  `character_talent.spell = 35395` rows to `90060` (otherwise
  `Player::_LoadTalents` aborts on login because `35395` is no longer a talent
  rank) and grants baseline `35395` in `character_spell` (`specMask = 255`) to
  existing Paladins of level 6+. It is not part of this world manifest.
- **Rerun/update safety:** a transaction deletes/recreates only the owned
  `talent_dbc`/`spell_dbc` rows, its script mapping and `35395` trainer rows
  (then reinserts `35395` trainer rows from `498`). The separate character
  migration is idempotent; verify `SELECT COUNT(*) FROM character_talent
  WHERE spell = 35395` is `0` before starting the new server.
- **Verification:** apply twice; query `talent_dbc` `1823` (`SpellRank_1 =
  90060`), `spell_dbc` `35395`/`90060`/`90061`, `spell_script_names` for
  `35395`, trainer rows for `35395` (`ReqLevel=6`), and the `acore_characters`
  pre/post checks from the migration header; rebuild/restart and test trainer
  learn at level 6, talent replacement, stack/refresh behavior and absence
  effect without talent.

### `classic_blacksmithing_recipes.sql`

- **Verified purpose/tables:** creates 152 new items `92200`–`92351` in
  `item_template` (132 crafted/utility items plus 20 `Planos:` endgame plans),
  esES names in `item_template_locale`, 152 `item_dbc` overlay rows, 145 new
  `spell_dbc` rows `90200`–`90344` (112 original recipes `90200`–`90311`, 10
  temporary-enhancement use spells `90312`–`90321`, 2 shield block proc auras
  `90322`–`90323`, 1 movement-speed equip aura `90324` and 20 endgame recipes
  `90325`–`90344`), 132 `skilllineability_dbc` rows `30200`–`30331` (skill
  line `164`), 10 `spellitemenchantment_dbc` rows `3900`–`3909`, 173
  `trainer_spell` rows for templates `616`/`617`/`618`, 10 `npc_vendor` rows for
  endgame reputation plans and 10 `creature_loot_template` rows for unbound
  boss-drop plans at 30–35% (project 30–50% band).
- **Dependencies/assumptions:** runtime dependencies are the base world tables
  (`item_template`, `item_template_locale`, `item_dbc`, `spell_dbc`,
  `skilllineability_dbc`, `spellitemenchantment_dbc`, `trainer_spell`,
  `npc_vendor`, `creature_loot_template`, `creature_template`), referenced base
  material item IDs (including AQ20 scarabs `20858`/`20865` and Frozen Rune
  `22682`), vendors `12944`/`11536`/`15179`/`13278`/`14921`, boss entries
  `12057`/`12056`/`12017`/`14020`/`11583`/`15348`/`15339`/`15509`/`15299`/
  `15276`, and `mod-individual-progression` trainer templates `616`/`617`/`618`. `professions.sql` in that module recreates all
  `trainer_spell` rows for those templates, so reapply this file after module
  updates. The rows
  were designed by cloning/consulting canonical base rows (`2662`, `2828`,
  `9784`, `13889` and item models) and canonical trainer costs, but this SQL
  hardcodes full rows and literal costs and does not query those base rows at
  runtime. `Spell.dbc`/`Item.dbc`/`SkillLineAbility.dbc`/
  `SpellItemEnchantment.dbc` contract rows are kept aligned in tracked DBC and
  client patches. Temporary enhancements use native
  `SPELL_EFFECT_ENCHANT_ITEM_TEMPORARY`; AzerothCore's default 3600-second
  duration is used for all ten (workbook 30-minute values are intentionally
  normalized to 60 minutes). No module or core patch and no
  `spell_script_names` rows are used; per-character exclusivity is relaxed.
- **Rerun/update safety:** transactional delete/recreate of only its owned ID
  ranges (including plan items `92330`–`92349`, plan vendor rows and plan loot
  rows) and its template 616/617/618 recipe rows. It does not delete other
  custom SQL rows. The hardcoded cloned values can drift from canonical base
  data after upstream/module updates and should then be reviewed.
- **Verification:** apply twice; query all item/locale/item_dbc/spell_dbc/
  skilllineability_dbc/spellitemenchantment_dbc/trainer_spell/npc_vendor/
  creature_loot_template counts and sample rows; test trainer learning,
  crafting, endgame vendor/drop plan acquisition (including plans visible,
  unbound and 30–35% boss drops), temporary-slot behavior, weapon competition,
  shield block procs and speed non-stacking in game.

### `classic_blacksmithing_rebalance.sql`

- **Verified purpose/tables:** updates 76 existing `item_template` entries
  with armor, damage/speed, resistance and normalized stat slots from the
  feature workbook; inserts/updates 98 existing recipe `spell_dbc` rows with
  final reagent arrays and counts; updates 1 `creature_template` row (`13278`
  `npcflag=131`) so Duke Hydraxis can sell the Hydraxian Waterlords endgame
  plan. Existing item spell effects, names, levels, quality, models, binding
  and requirements are left untouched; item `block` is not changed by this
  file (block is only assigned to new shields).
- **Dependencies/assumptions:** all 76 item entries must exist for the updates
  to affect rows; the 98 recipe spells must exist in base `Spell.dbc` for the
  client contract and the `INSERT IGNORE` row seed (the targeted `UPDATE` also
  works if a `spell_dbc` row already exists). Client `Spell.dbc` rows are
  updated to match.
- **Rerun/update safety:** absolute idempotent `UPDATE`s on item fields and
  reagent fields; `INSERT IGNORE` full `spell_dbc` rows followed by targeted
  reagent `UPDATE`s. Reapplying restores workbook values and can overwrite
  later manual edits to those fields.
- **Verification:** apply twice; verify 76 item updates, 98 recipe reagent
  rows, 1 `creature_template` `npcflag` update (`13278`), zero modifications
  to existing item spell effects, and matching tracked `Spell.dbc` reagent
  arrays; test representative recipe costs and endgame vendor interaction in
  game.
  Static contract checked with
  `scripts/agent/validate_profession_feature.py --spec
  scripts/agent/profession_specs/classic-blacksmithing-1-300.json`; rollback
  notes live in [`../features/classic-blacksmithing-1-300.md`](../features/classic-blacksmithing-1-300.md).

### `classic_jewelry_recipes.sql`

- **Verified purpose/tables:** creates 95 items `92400`–`92494` in
  `item_template` (74 crafted items and 21 design recipe items), esES names in
  `item_template_locale`, 95 `item_dbc` overlay rows, 74 new `spell_dbc`
  recipes `90400`–`90473` (all-effect-24 crafting spells with contiguous
  workbook reagents), 74 `skilllineability_dbc` rows `30400`–`30473` (skill
  `755`), one `itemlimitcategory_dbc` row `100` (`Quantity=1`), 86
  `trainer_spell` rows for cumulative tiers `111` (recipes `90400`–`90411`),
  `112` (`90400`–`90420`) and `113` (`90400`–`90452`), 41 `npc_vendor` rows for
  BoP rare design items `92474`–`92488` at faction vendors, and 6
  `creature_loot_template` rows where Molten Core bosses drop unbound epic
  designs `92489`–`92494` at 35%, quantity 1 (project 30–50% boss recipe drop
  band). All design items are visible to every player; SkillLineAbility
  thresholds are clamped to the classic 300 cap.
- **Dependencies/assumptions:** runtime dependencies are the base world tables
  (`item_template`, `item_template_locale`, `item_dbc`, `spell_dbc`,
  `skilllineability_dbc`, `itemlimitcategory_dbc`, `trainer_spell`,
  `npc_vendor`, `creature_loot_template`), the base material item IDs, the
  faction vendor IDs `10856`/`10857`/`11536`/`12944`/`15179`, trainer IDs
  `111`/`112`/`113`, and Molten Core boss entries `12118`/`11982`/`12259`/
  `12057`/`12264`/`12056`. Recipe spells clone canonical Jewelcrafting recipe
  structure from the workbook model-base items and hardcode full rows; they do
  not query base rows at runtime. The new `ItemLimitCategory` row imposes the
  shared one-of-six limit on the epic rings; no module or core patch is used.
  The workbook's phase restriction is not implemented; the six epic recipes
  are dropped by Molten Core bosses instead.
- **Rerun/update safety:** transactional delete/recreate of only its owned ID
  ranges, item/trainer/vendor/loot rows and ItemLimitCategory overlay. It does
  not delete unrelated custom SQL rows. Hardcoded cloned values and base
  drop/vendor data can drift after upstream updates and should then be
  reviewed.
- **Verification:** apply twice; query all item/locale/item_dbc/spell_dbc/
  skilllineability_dbc/itemlimitcategory_dbc/trainer_spell/npc_vendor/
  creature_loot_template counts and sample rows; verify `ItemLimitCategory`
  row `100` and the six boss design drops `92489`–`92494`; test trainer
  learning, vendor reputation visibility, design learning from boss drops,
  crafting, unique-equipped and one-of-six epic limits in game.

### `classic_jewelry_rebalance.sql`

- **Verified purpose/tables:** updates 28 existing `item_template` entries with
  fixed stat slots only from the feature workbook, and inserts/updates 38
  existing recipe `spell_dbc` rows with final reagent arrays and counts.
  Existing item spell effects, names, levels, quality, models, binding,
  requirements, armor, damage, resistances and random properties are left
  untouched.
- **Dependencies/assumptions:** all 28 item entries and 38 recipe spells must
  exist in base data (the recipe spells must be present in tracked
  `Spell.dbc` for the client contract). Tracked `Spell.dbc` rows are updated to
  match.
- **Rerun/update safety:** absolute idempotent `UPDATE`s on stat/reagent
  columns; `INSERT IGNORE` full `spell_dbc` row seed followed by targeted
  reagent updates. Reapplying restores workbook values and can overwrite later
  manual edits to those fields.
- **Verification:** apply twice; verify 28 item stat updates, 38 recipe reagent
  rows, zero modifications to existing item spell effects, and matching
  tracked `Spell.dbc` reagent arrays; test representative recipe costs in
  game. Static contract checked with
  `scripts/agent/validate_profession_feature.py --spec
  scripts/agent/profession_specs/classic-jewelry-1-300.json`; rollback notes
  live in [`../features/classic-jewelry-1-300.md`](../features/classic-jewelry-1-300.md).

### `classic_leatherworking_recipes.sql`

- **Verified purpose/tables:** creates 102 items `92500`–`92595` and
  `93000`–`93005` in `item_template` (77 crafted items `92500`–`92573` and
  `93003`–`93005`, and 25 pattern recipe items `92574`–`92595` and
  `93000`–`93002`), esES names/descriptions in `item_template_locale`, 102
  `item_dbc` overlay rows, 85 new `spell_dbc` rows `90500`–`90584` (77 recipe
  spells and 8 permanent leg reinforcement use spells), 77
  `skilllineability_dbc` rows `30500`–`30576` (skill `165`), 8
  `spellitemenchantment_dbc` rows `4000`–`4007`, 74 `trainer_spell` rows for
  `mod-individual-progression` templates `631` (Journeyman, <=75, 6 rows),
  `632` (Expert, <=150, 16 rows) and `633` (Artisan, all 52 recipes,
  `90500`–`90545` and `90566`–`90571`), 13 `npc_vendor`
  rows for 10 vendor patterns at faction vendors, and 15
  `creature_loot_template` rows where dungeon/raid bosses drop 15 patterns at
  30%/35% with quantity 1 (project 30–50% band). The six new block rows are
  `93000`–`93002` patterns and `93003`–`93005` crafted (`P075`–`P077`).
- **Dependencies/assumptions:** runtime dependencies are the base world tables
  (`item_template`, `item_template_locale`, `item_dbc`, `spell_dbc`,
  `skilllineability_dbc`, `spellitemenchantment_dbc`, `trainer_spell`,
  `npc_vendor`, `creature_loot_template`), base material item IDs, faction
  vendor IDs `11557`/`15179`/`10856`/`10857`/`12944`/`14921`,
  `mod-individual-progression` trainer templates `631`/`632`/`633` and their
  rank costs, and boss entries `10440`/`11489`/`1853`/`10363`/
  `9017`/`11982`/`14507`/`12435`/`11983`/`15339`/`15510`/`15509` plus new
  `12264`/`13020`/`15517` (lootid equal to entry convention; verify new entries
  in base data). Recipe/use spells clone canonical
  Leatherworking recipe and leg-armor spell structure from the workbook model
  items and hardcode full rows; they do not query base rows at runtime.
  Permanent leg reinforcements use `SPELL_EFFECT_ENCHANT_ITEM` (`53`) in the
  native permanent enchant slot with `Flags=1` (`ENCHANTMENT_CAN_SOULBOUND`).
  Use spells use native `BaseLevel` values (`15/20/30/35/45/50/60/60`, capped
  at classic level 60); the core compares `BaseLevel` against the target
  garment's `RequiredLevel` when non-zero (falling back to `ItemLevel`), so the
  workbook's iLvl 65 for `P074` is relaxed. The item `RequiredLevel` enforces
  the character-level use gate and the enchantment `MinLevel` only gates stat
  application. No module or core patch is used. SkillLineAbility trivial
  thresholds are clamped at the classic 300 cap. All 25 pattern items are
  visible to every player (`Flags=64`); the 10 vendor patterns are BoP
  (`bonding=1`) and the 15 boss-drop patterns are unbound (`bonding=0`). All 15
  epic crafted pieces are BoE (`bonding=2`).
- **Rerun/update safety:** transactional delete/recreate of only its owned ID
  ranges, item/locale/item_dbc/spell/skilllineability/enchantment/trainer/
  vendor/loot rows. It does not delete unrelated custom SQL rows. Hardcoded
  cloned values, trainer costs, vendor data and boss loot tables can drift
  after upstream updates and should then be reviewed.
- **Module trainer dependency:** trainer rows target
  `mod-individual-progression` templates `631`/`632`/`633`
  (`data/sql/world/base/professions.sql`; Akham `16728` maps to `632`).
  Because that module deletes and recreates all `trainer_spell` rows for those
  templates, reapply this file after module updates.
- **Verification:** apply twice; query all item/locale/item_dbc/spell_dbc/
  skilllineability_dbc/spellitemenchantment_dbc/trainer_spell/npc_vendor/
  creature_loot_template counts and sample rows; test trainer learning at
  module templates `631`/`632`/`633`, vendor
  reputation visibility, pattern learning, boss pattern drops, crafting,
  native garment-level gating/acceptance, reinforcement replacement/competition,
  soulbinding and disenchant behavior in game. Static contract checked with
  `scripts/agent/validate_profession_feature.py --spec
  scripts/agent/profession_specs/classic-leatherworking-1-300.json`.

### `classic_leatherworking_rebalance.sql`

- **Verified purpose/tables:** updates 80 existing `item_template` entries with
  fixed stat slots from the feature workbook (plus `RequiredLevel=40` for
  `8187`, `8189`, `8198`, `8203` and `8205`), and inserts/updates 37 existing
  recipe `spell_dbc` rows with final reagent arrays and counts. Existing item
  spell effects, names, levels, quality, models, binding, armor, resistances
  and item sets are left untouched.
- **Dependencies/assumptions:** all 80 item entries and 37 recipe spells must
  exist in base data (the recipe spells must be present in tracked
  `Spell.dbc` for the client contract). Tracked `Spell.dbc` rows are updated to
  match. `4243` is included in the absolute stat updates even though its final
  stats equal its current stats.
- **Rerun/update safety:** absolute idempotent `UPDATE`s on stat/reagent/
  required-level columns; `INSERT IGNORE` full `spell_dbc` row seed followed by
  targeted reagent updates. Reapplying restores workbook values and can
  overwrite later manual edits to those fields.
- **Verification:** apply twice; verify 80 item updates, 37 recipe reagent rows,
  zero modifications to existing item spell effects, and matching tracked
  `Spell.dbc` reagent arrays; test representative recipe costs in game. Static
  contract checked with
  `scripts/agent/validate_profession_feature.py --spec
  scripts/agent/profession_specs/classic-leatherworking-1-300.json`; rollback
  notes live in
  [`../features/classic-leatherworking-1-300.md`](../features/classic-leatherworking-1-300.md).

### `classic_tailoring_recipes.sql`

- **Verified purpose/tables:** creates 97 items `92600`-`92696` in
  `item_template` (69 crafted items `92600`-`92658`, `92678`, `92688`-`92696`,
  and 28 pattern recipe items `92659`-`92677`, `92679`-`92687`), esES
  names/descriptions in `item_template_locale`, 97 `item_dbc` overlay rows, 78
  new `spell_dbc` rows `90600`-`90677` (69 recipe spells and 9 permanent
  spellthread use spells), 69 `skilllineability_dbc` rows `30600`-`30668`
  (skill `197`), 9 `spellitemenchantment_dbc` rows `4100`-`4108`, 63
  `trainer_spell` rows for `mod-individual-progression` templates `636`
  (Journeyman, <=75, 5 rows), `637` (Expert, <=150, 17 rows) and `638`
  (Artisan, all 41 recipes), 22 `npc_vendor` rows for patterns and 6
  `creature_loot_template` rows for unbound 35% boss pattern drops.
- **Dependencies/assumptions:** requires base tables plus Tailoring skill line
  `197`, `mod-individual-progression` trainer templates `636`/`637`/`638`
  (`data/sql/world/base/professions.sql`; template `108`, Shadoweave
  specialization, is intentionally untouched), existing vendors `2672`,
  `6568`, `11189`, `7940`, `11536`, `15293`, `12944`, `11557`, `14921`, base
  material items and base model/bag/thread reference items. Recipe/use spells
  clone canonical Tailoring spell structures and hardcode full rows; they do
  not query base rows at runtime. Patterns use class `9`/subclass `2`; all are
  visible (`Flags=64`), the 18 level-300 reputation patterns bind on pickup
  (`bonding=1`), the four neutral-city patterns remain tradeable (`bonding=0`)
  and the six boss-drop patterns are unbound (`bonding=0`, no loot
  `conditions`). The 15 epic pieces (`S038`-`S042`, `S060`-`S069`) are BoE
  (`bonding=2`) with no Tailoring equip skill and span the P1–P6 item-level
  ladder 66–80. Boss drop entries are `12259`/`11583`/`14834`/`15340`/`15727`/
  `15989` for `S061`/`S063`/`S065`/`S066`/`S068`/`S069`. Bags carry explicit
  `ContainerSlots`, `BagFamily` and subclass; permanent spellthreads use
  `SPELL_EFFECT_ENCHANT_ITEM` (`53`) in the native permanent enchant slot with
  `Flags=1` and support 1–2 stat effects per enchantment. SkillLineAbility
  thresholds are clamped to the classic cap (`High <= 300`, `Low < High`).
- **Rerun/update safety:** transactional and idempotent for its owned ranges
  (delete only owned new item/spell/SLA/enchantment/trainer/vendor/loot rows
  before recreating them); no base row is deleted. Reapply after updating
  `mod-individual-progression`, whose `professions.sql` recreates all
  `trainer_spell` rows for `636`/`637`/`638`.
- **Verification:** apply twice in DEV and inspect trainer/vendor visibility,
  bag filters and spellthread replacement behavior in `enUS`/`esES`; static
  contract checked with `scripts/agent/validate_profession_feature.py --spec
  scripts/agent/profession_specs/classic-tailoring-1-300.json`. Live DEV
  application remains pending; trainer mapping `636`/`637`/`638` is verified
  from the module source (`Lawrence Schneider 1300 -> 636`).

### `classic_tailoring_rebalance.sql`

- **Verified purpose/tables:** updates 67 existing `item_template` entries with
  fixed stat slots from the feature workbook (stat columns only; armor,
  resistances, level, models, effects and sets are preserved), and
  inserts/updates 33 existing recipe `spell_dbc` rows with final reagent arrays
  and counts.
- **Dependencies/assumptions:** all 67 item entries and 33 recipe spells must
  exist in base data (the recipe spells must be present in tracked
  `Spell.dbc` for the client contract). Tracked `Spell.dbc` rows are updated to
  match. The four cost-only bag recipes (`5764`, `5765`, `14046`, `14156`) have
  no item stat update.
- **Rerun/update safety:** absolute idempotent `UPDATE`s on stat/reagent
  columns; `INSERT IGNORE` full `spell_dbc` row seed followed by targeted
  reagent updates. Reapplying restores workbook values and can overwrite later
  manual edits to those fields.
- **Verification:** apply twice; verify 67 item updates, 33 recipe reagent
  rows, zero modifications to existing item armor/resistances/spell effects,
  and matching tracked `Spell.dbc` reagent arrays; test representative recipe
  costs in game. Static contract checked with
  `scripts/agent/validate_profession_feature.py --spec
  scripts/agent/profession_specs/classic-tailoring-1-300.json`; rollback notes
  live in
  [`../features/classic-tailoring-1-300.md`](../features/classic-tailoring-1-300.md).

### `classic_alchemy_recipes.sql`

- **Verified purpose/tables:** creates 75 items `92700`–`92774` in
  `item_template` (57 crafted consumables `92700`–`92756` and 18 formula
  items `92757`–`92774`), esES names/descriptions in `item_template_locale`,
  75 `item_dbc` overlay rows, 132 new `spell_dbc` rows `90800`–`90931`
  (57 recipe spells `90800`–`90856`, 57 use spells `90857`–`90913` and 18
  private use-spell clones `90914`–`90931` for adjusted existing items),
  57 `skilllineability_dbc` rows `30700`–`30756` (skill `171`), 60
  `trainer_spell` rows for module templates `611` (7), `612` (14) and `613`
  (39), 7 `npc_vendor` rows for vendor formulas, 11 unbound
  `creature_loot_template` rows for boss formula drops at 30–50%, and 50
  `spell_group` memberships (group `1`
  battle/flask, group `2` guardian/flask and six cloned guardian elixirs).
  Use spells implement native heal, energize, stat/rating auras, timed potion
  buffs, out-of-combat channeled mana (`A030` Focus Potion) and persistent
  flask auras; crafted item rows mirror native item-level cooldown categories
  (`4`/60000 potions, `79`/3000 elixirs/flasks).
- **Dependencies/assumptions:** base world overlay tables and
  `spell_group`/`spell_group_stack_rules` groups 1/2, Alchemy skill line `171`,
  module Alchemy trainer templates `611`/`612`/`613`, base material item IDs,
  vendor IDs `11536`/`12944`/`15179`/`14921`, existing adjusted item IDs and
  boss entries `1853`/`10363`/`13280`/`11988`/`11982`/`13020`/`14509`/`15348`/
  `15339`/`14020`/`9019`. All formula items are visible for every player with
  `Flags=64` (`PLAYERCAST`, no `HIDE_UNUSABLE_RECIPE`), `RequiredSkill=171` and
  `RequiredSkillRank=300`: vendor formulas are BoP (`bonding=1`) and the 11
  boss drops are unbound (`bonding=0`) with no loot `conditions`.
  `mod-individual-progression` `professions.sql`
  recreates all `trainer_spell` rows for `611`/`612`/`613`, so reapply this
  file and the rebalance file after module updates. Hardcoded spell/item rows
  do not query base rows at runtime.
- **Rerun/update safety:** transactional delete/recreate of only its owned
  ranges, trainer/vendor/loot rows, legacy boss-formula `conditions` rows and
  `spell_group` rows for use spells/clones `90857`–`90931`. It does not delete
  unrelated custom SQL rows.
  Base references and cloned values can drift after upstream/module updates.
- **Verification:** apply twice; query all item/locale/item_dbc/spell_dbc/
  skilllineability_dbc/trainer_spell/npc_vendor/creature_loot_template/
  spell_group counts and sample rows; verify potion category/
  cooldown, elixir and flask `spell_group` membership/persistence/attributes,
  cloned guardian elixirs, formula visibility/requirements, unbound boss-drop
  formulas without loot conditions and Focus channel flags in game. Static contract checked with
  `scripts/agent/validate_profession_feature.py --spec
  scripts/agent/profession_specs/classic-alchemy-1-300.json`.

### `classic_alchemy_rebalance.sql`

- **Verified purpose/tables:** seeds/updates 33 existing `spell_dbc` recipe
  rows (`INSERT IGNORE` final tracked rows plus absolute UPDATEs: reagent
  arrays and `EffectBasePoints_1` yield); updates 19 existing
  `item_template` rows (18 `spellid_1` repoints to private use-spell clones
  `90914`–`90931`, and `3830` `RequiredSkillRank=140` for `R012`); updates 33
  existing `skilllineability_dbc` rows (`MinSkillLineRank`); and 15
  `trainer_spell` `ReqSkillRank` updates across module templates
  `611`/`612`/`613` (26 cumulative rows, exact `SpellId = <id> AND TrainerId
  IN (611,612,613)` predicates). Existing recipe names, levels, durations,
  learning sources and SLA colour thresholds are preserved; the 18 base use
  spells stay untouched.
- **Dependencies/assumptions:** all targeted base spell/SLA/item rows must
  exist in tracked DBC and the world overlay tables; clone IDs
  `90914`–`90931` and their guardian `spell_group` memberships are created by
  `classic_alchemy_recipes.sql` earlier in the manifest; trainer requirement
  updates hit whatever rows exist in templates `611`/`612`/`613` and must be
  reapplied after `professions.sql`.
- **Rerun/update safety:** absolute idempotent upgrades; `INSERT IGNORE` seeds
  DBC overlay rows before targeted UPDATEs. Reapplying restores the feature's
  final values and overwrites later manual edits to those columns.
- **Verification:** apply twice; verify 33 recipe spell updates, 19 item
  updates (18 clone repoints + `3830` skill), 33 SLA updates, 15 trainer
  updates/26 rows, zero edits to base use spells or other item stats/names,
  and matching tracked `Spell.dbc`/`SkillLineAbility.dbc` (including byte-
  identical base use spells); test representative recipe effects/costs/yields
  and skill thresholds in game. Rollback notes live in
  [`../features/classic-alchemy-1-300.md`](../features/classic-alchemy-1-300.md).

### `classic_engineering_recipes.sql`

- **Verified purpose/tables:** creates 74 items `92800`–`92873` in
  `item_template` (56 crafted items `92800`–`92855` and 18 schematics
  `92856`–`92873`), esES names/descriptions in `item_template_locale`, 74
  `item_dbc` overlay rows, 82 new `spell_dbc` rows `91000`–`91081` (56 recipe
  spells `91000`–`91055` and 26 use spells `91056`–`91081`), 56
  `skilllineability_dbc` rows `30800`–`30855` (skill `202`), 2
  `spellitemenchantment_dbc` rows `4200`–`4201`, 60 `trainer_spell` rows for
  base specialist templates `103` (Goblin, `ReqAbility1=20222`, 3 rows) and
  `109` (Gnomish, `ReqAbility1=20219`, 3 rows) plus
  `mod-individual-progression` common templates `626` (Journeyman, <=75, 7
  rows), `627` (Expert, <=150, 15 rows) and `628` (Artisan, all 32 common
  rows), 8 `npc_vendor` rows for vendor schematics, 10
  `creature_loot_template` rows for unbound boss schematic drops at 30–50%
  (no loot conditions), and the repair-only summon template
  `creature_template` `90400` (model display `14379` in
  `creature_template_model`, esES row in `creature_template_locale`).
- **Dependencies/assumptions:** requires base world overlay tables plus
  `trainer_spell`, `npc_vendor`, `creature_loot_template`,
  `creature_template`, `creature_template_model`, `creature_template_locale`,
  Engineering skill line `202`, module trainer templates `626`/`627`/`628`
  (`data/sql/world/base/professions.sql`), base specialist templates
  `103`/`109` with abilities `20222`/`20219`, vendors `11536`/`12944`/`15179`/
  `14921`, boss entries `8983`/`1853`/`10363`/`10997`/`11988`/`12057`/`14020`/
  `12017`/`15339`/`15348`, and base material/model item/display IDs. Recipe
  and use spells clone canonical Engineering structures and hardcode full rows;
  they do not query base rows at runtime. Schematics use class `9`/subclass `3`,
  visible `Flags=64`, `RequiredSkill=202`, `RequiredSkillRank=300`; vendor
  schematics are BoP (`bonding=1`) and boss-drop schematics are unbound
  (`bonding=0`); branch
  schematics and branch trinkets carry `requiredspell` `20222`/`20219` while
  branch bombs remain usable by either specialist. Scopes use permanent
  `SPELL_EFFECT_ENCHANT_ITEM` (`53`) with `EquippedItemClass=2`,
  `EquippedItemSubclass=262156`, and `SpellItemEnchantment` rows `4200`/`4201`
  (`EffectArg=20`, values 5/9, `Flags=1`). Bombs mirror native category
  `24`/60000 and carry `SPELL_ATTR2_CANT_CRIT`; filters mirror potion category
  `4`/60000 (native protection-potion cadence instead of workbook 120 s);
  trinkets use `1141`/20000 plus 120 s self cooldown except `I036`, which uses
  bomb category `24`/60000 with its own 120 s cooldown; signals use
  `1168`/120000; evacuation line uses `1199`/300000; and the automaton uses
  `1193`/900000. SkillLineAbility thresholds are clamped at the classic 300 cap
  (`High <= 300`, `Low < High`).
  The new template `90400` uses `npcflag=4096` (repair only) and no vendor flags.
- **Rerun/update safety:** transactional and idempotent for its owned ranges
  and rows (delete only items `92800`–`92873`, locales, item DBC rows, spells
  `91000`–`91081`, SLA `30800`–`30855`, enchantments `4200`–`4201`, trainer
  rows for `103`/`109`/`626`/`627`/`628` in `91000`–`91055`, its vendor/loot
  rows, legacy boss-schematic `conditions` rows and template/model/locale
  `90400` before recreating); no base
  row is deleted. Reapply after updating `mod-individual-progression`, whose
  `professions.sql` recreates all `trainer_spell` rows for `626`/`627`/`628`
  and whose `vanilla_item_changes.sql` overrides item `10518` cooldown.
- **Verification:** apply twice in DEV; query all item/locale/item_dbc/spell_dbc/
  skilllineability_dbc/spellitemenchantment_dbc/trainer_spell/npc_vendor/
  creature_loot_template/creature_template counts and sample rows;
  verify common/specialist trainer visibility and abilities, visible unbound
  boss schematic drops with no loot conditions, branch trinket equip/use gating, bomb shared
  cooldown, filter/potion lockout, trinket cooldown, scope application/replacement,
  evacuation line shared cooldown, signal visuals/cooldowns and repair-only
  automaton behavior in `enUS`/`esES`. Static contract checked with
  `scripts/agent/validate_profession_feature.py --spec
  scripts/agent/profession_specs/classic-engineering-1-300.json`.

### `classic_engineering_rebalance.sql`

- **Verified purpose/tables:** seeds/updates 29 existing `spell_dbc` recipe rows
  with final reagent arrays and fixed yield (`EffectBasePoints_1`,
  `EffectDieSides_1`), and updates 2 existing `item_template` rows for shared
  cooldown alignment (`10518` Parachute Cloak `spellcooldown_1=300000`,
  `spellcategory_1=1199`, `spellcategorycooldown_1=300000`; `18232` Field Repair
  Bot 74A `spellcategorycooldown_1=900000`). Existing requirements, names,
  learning sources, statistics and effects are preserved; no use spell is
  modified.
- **Dependencies/assumptions:** all 29 recipe spells must exist in base data and
  tracked `Spell.dbc`; tracked `Spell.dbc` rows are updated to match. Items
  `10518` and `18232` must exist in base `item_template`.
  `mod-individual-progression`'s `vanilla_item_changes.sql` overrides `10518`
  with a 30-min self cooldown, so reapply this rebalance file after module
  updates to restore the shared 5-min category `1199` cooldown.
- **Rerun/update safety:** absolute idempotent `UPDATE`s after `INSERT IGNORE`
  full `spell_dbc` row seeds; reapplying restores the feature values and can
  overwrite later manual edits to those columns.
- **Verification:** apply twice; verify 29 recipe reagent/yield updates, 2 item
  cooldown updates, unchanged base use spells and matching tracked `Spell.dbc`
  reagent/yield rows; test representative recipe costs/yields and the shared
  cooldowns in game. Rollback notes live in
  [`../features/classic-engineering-1-300.md`](../features/classic-engineering-1-300.md).

### `classic_enchanting_recipes.sql`

- **Verified purpose/tables:** creates 77 items `92900`-`92976` in
  `item_template` (48 scrolls `92900`-`92947` and 29 formulas `92948`-`92976`),
  esES names/descriptions in `item_template_locale`, 77 `item_dbc` overlay
  rows, 51 new `spell_dbc` rows `91100`-`91150` (48 effect-53 recipes
  `91100`-`91147` plus 3 hidden school power auras `91148`-`91150`), 62
  `spellitemenchantment_dbc` rows `4300`-`4361` (48 new recipes and 14 private
  clones for existing adjusted spells), 48 `skilllineability_dbc` rows
  `30900`-`30947` (skill `333`), 49 `trainer_spell` rows for module templates
  `621`/`622`/`623`, 12 `npc_vendor` formula rows and 17 unbound
  `creature_loot_template` drops at 30% (project 30–50% band, visible to all,
  no `conditions`).
- **Dependencies/assumptions:** requires base spells `7457`, `25064`-`25066`
  and the 40 adjusted classic spell IDs; existing vendors `11536`, `11557`,
  `12944`, `14921`, `15419`; boss entries listed in the feature contract;
  `mod-individual-progression` trainer templates `621`/`622`/`623`; and base
  material IDs from the workbook. Existing base formula items and routes for
  the 11 recovered spells are preserved untouched.
- **Rerun/update safety:** transactional, idempotent cleanup deletes only the
  owned item/spell/SLA/enchantment ranges, its trainer rows for
  `621`/`622`/`623`, its vendor rows and its loot rows before recreating them.
  `professions.sql` from the module recreates trainer rows, so reapply this
  file after module updates.
- **Verification:** apply twice; query the exact row counts and localized
  names, effect-53/enchantment/scroll links, trainer costs and vendor/loot
  rows, then perform the in-game acceptance matrix in
  [`../features/classic-enchanting-1-300.md`](../features/classic-enchanting-1-300.md).

### `classic_enchanting_rebalance.sql`

- **Verified purpose/tables:** seeds/updates 40 existing `spell_dbc` rows
  (`7457`, `7748`, `7771`, `7788`, `7745`, `13421`, `7857`, `7863`, `13485`,
  `13503`, `13607`, `13622`, `13644`, `13648`, `13663`, `13693`, `13700`,
  `13836`, `13858`, `13887`, `13917`, `13937`, `13941`, `13943`, `20015`,
  `20028`, `20035`, `20036`, `22750`, `25072`-`25074`, `25078`-`25084`,
  `25086`) with final reagent arrays, `BaseLevel`, 14 private clone repoints and
  15 localized descriptions; seeds/updates 40 existing
  `skilllineability_dbc` `MinSkillLineRank` rows. It mutates no base
  `item_template`, base `trainer_spell` or shared base
  `SpellItemEnchantment` row.
- **Dependencies/assumptions:** all 40 spells and their base SLA rows must exist
  in base/tracked DBC; tracked `Spell.dbc` and `SkillLineAbility.dbc` are
  updated to match. Rollback requires restoring the 40 affected rows from
  backup or inverse SQL plus the prior tracked DBC/archive revisions.
- **Rerun/update safety:** absolute idempotent `UPDATE`s after `INSERT IGNORE`
  full overlay row seeds; reapplying restores feature values and can overwrite
  later manual edits to those columns.
- **Verification:** apply twice; inspect the 40 spell/SLA rows and tracked DBC
  parity, then verify reagents, target `BaseLevel`, cloned enchantment stats
  and descriptions in game.

## Cross-cutting open issues and recommendations

- Maintain `../CUSTOM-CONTENT.md`; its aggregate identifier tables require
  collision checks before new allocations and its DBC/client contracts remain
  unverified at deployment time.
- Keep `manifest.txt` complete and update its explicit post-module overlay order
  whenever SQL is added, removed, or gains a dependency.
- Resolve the curio `BagFamily` contradiction and live Transmog token usability.
  Effective DEV token settings are observed, but no token-consumption test exists.
- Preserve non-secret deployment inputs for module SQL, DBC/client patches, and
  runtime settings; current custom world SQL alone cannot reconstruct them.

## Evidence

Each SQL file, relevant core loot/object code, current base schema, and relevant
Individual Progression/Transmog module source/data were inspected read-only on
2026-09-19. No database was queried or modified in this audit.
