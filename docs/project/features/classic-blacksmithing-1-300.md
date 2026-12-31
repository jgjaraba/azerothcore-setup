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
- Adds **20 new skill-300 endgame recipes** (`BE01`–`BE20`) with quality 4
  crafted equipment: 11 plate armor pieces covering all eight armor slots,
  3 shields and 6 weapons. All are BoE, item level 66–80, required level 60,
  reuse existing display IDs and consume only existing base materials
  (including AQ20 scarabs for `BE05`/`BE08` and Frozen Rune `22682` for
  `BE19`/`BE20`); no new crafting material is introduced. The endgame item-level
  ladder mirrors the Leatherworking/Tailoring phase framing: 66 (P1), 68 (P4 ZG),
  72 (P5 AQ20), 74 (P3 BWL), 78 (P5 AQ40) and 80 (P6 Naxxramas). Ten plans are
  sold by reputation (Thorium Brotherhood, Argent Dawn, Cenarion Circle,
  Hydraxian Waterlords and Zandalar Tribe), and ten are boss drops from Molten
  Core, Blackwing Lair, AQ20 and AQ40. Vendor plans are BoP; boss-drop plans are
  unbound (`bonding=0`) and visible to all players without loot `conditions`,
  with independent drop rolls in the project 30–50% band (30–35% implemented).
  All plans use `Flags=64` and `Planos: …` / `Plans: …` names.
- Each recipe creates one item. New equipment is bind-on-equip. All new
  recipes use the non-specialization Blacksmithing templates provided by
  Grimfeather `mod-individual-progression` (`data/sql/world/base/professions.sql`):
  **616** (Journeyman), **617** (Expert) and **618** (Artisan). They follow
  the module's cumulative tier structure: 616 teaches recipes with minimum
  skill <=75 (16 rows), 617 teaches <=150 (45 rows), and 618 teaches all 112
  classic recipes up to skill 300, for 173 `trainer_spell` rows total.
  Reapply `classic_blacksmithing_recipes.sql` after updating that module,
  because its `professions.sql` recreates `trainer_spell` for those templates.
  SkillLineAbility uses the shared classic curve
  `Low = min(minimum + 10, 299)` and `High = min(minimum + 30, 300)`, clamped
  to the classic `300` cap.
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

### Endgame recipes implemented (skill 300)

| Key | Item | Type | Source |
|---|---|---|---|
| `BE01` | Cinderforge Bulwark / Baluarte Forjaceniza | Shield, tank/fire resistance | Thorium Brotherhood, Revered, 10 g |
| `BE02` | Black Anvil Warplate / Coraza de Yunque Negro | Plate chest, tank/fire resistance | Thorium Brotherhood, Exalted, 20 g |
| `BE03` | Dawnwarden's Helm / Yelmo del Guardián del Alba | Plate helm, tank/shadow resistance | Argent Dawn, Exalted, 20 g |
| `BE04` | Dawnsteel Greatsword / Mandoble de Acero del Alba | Two-handed sword, DPS | Argent Dawn, Revered, 12 g |
| `BE05` | Thornwarden Legplates / Quijotes del Guardián de Espinas | Plate legs, tank/nature resistance (AQ20 scarabs) | Cenarion Circle, Revered, 10 g |
| `BE06` | Tideforged Shoulderguards / Hombreras Forjatamar | Plate shoulders, tank/frost resistance | Hydraxian Waterlords, Exalted, 20 g |
| `BE07` | Zulian Headhunter's Axe / Hacha Cazacabezas Zuliana | One-handed axe, DPS | Zandalar Tribe, Revered, 12 g |
| `BE08` | Grovekeeper's Greaves / Grebas del Guardián del Bosque | Plate boots, tank/nature resistance (AQ20 scarabs) | Cenarion Circle, Exalted, 15 g |
| `BE09` | Tectonic Legplates / Quijotes Tectónicos | Plate legs, tank | Garr (MC), 35% |
| `BE10` | Emberfall Reaver / Segadora de Brasas | Two-handed axe, DPS | Baron Geddon (MC), 35% |
| `BE11` | Dragonslayer's Pauldrons / Hombreras del Cazadragones | Plate shoulders, DPS | Broodlord Lashlayer (BWL), 35% |
| `BE12` | Chromatic Aegis / Égida Cromática | Shield, tank/elemental resistances | Chromaggus (BWL), 30% |
| `BE13` | Doomwing Warblade / Hoja de Guerra Alafunesta | One-handed sword, DPS | Nefarian (BWL), 30% |
| `BE14` | Hivewall Gauntlets / Guanteletes del Muro de la Colmena | Plate gloves, tank/nature resistance | Kurinnaxx (AQ20), 30% |
| `BE15` | Sunstrike Maul / Maza del Golpe Solar | Two-handed mace, DPS | Ossirian the Unscarred (AQ20), 35% |
| `BE16` | Hive Regent's Armguards / Brazales de la Reina de la Colmena | Plate bracers, DPS/nature resistance | Princess Huhuran (AQ40), 35% |
| `BE17` | Frostbound Girdle / Cinturón Atado al Hielo | Plate belt, tank/frost resistance | Viscidus (AQ40), 35% |
| `BE18` | Scepter of the Twin Emperors / Cetro de los Emperadores Gemelos | One-handed caster mace | Emperor Vek'lor (AQ40), 35% |
| `BE19` | Glacial Bulwark / Baluarte Glacial | Shield, tank/frost resistance (Frozen Rune) | Argent Dawn, Revered, 15 g |
| `BE20` | Rimeforged Warplate / Coraza Forjada en Escarcha | Plate chest, DPS/frost resistance (Frozen Rune) | Argent Dawn, Exalted, 20 g |

Boss-drop plans (`BE09`–`BE18`) are unbound (`bonding=0`) and visible to every
player; all loot rows have `Reference=0`, `QuestRequired=0`, `LootMode=1`, no
`conditions` and independent 30–35% drop chances. `BE18` drops only from
Emperor Vek'lor (`15276`), matching the single shared source cadence and the
30–50% policy. Vendor plans (`BE01`–`BE08`, `BE19`–`BE20`) are BoP
(`bonding=1`) and `RequiredReputationFaction`/`RequiredReputationRank`/`BuyPrice`
match their `npc_vendor` rows. `BE06` uses existing Duke Hydraxis (`13278`) as
the Hydraxian Waterlords vendor; the rebalance SQL adds the vendor flag
(`npcflag=131`) because the base NPC was a questgiver without vendor
interaction.

### Leveling mastery recipes implemented

Blacksmithing owns two armor-only leveling mastery tiers. The earlier weapon
recipes `93100`–`93103`, their recipe/proc spells `91200`–`91203` and SLA
`31000`–`31001` were retired and are not reused. All crafted items are
quality-4 BoP (no `RequiredSkill`), the patterns are BoP (`Flags=64`,
`bonding=1`) delivered as fixed quest rewards, the quest items are BoP class-12
(`maxcount=1`, `SellPrice=0`) with 100% boss drops, and no new crafting
material is introduced.

| Tier | Role | Crafted item | Pattern | Recipe / SLA | Model |
|---|---|---|---|---|---|
| `T1` | DPS (Warrior, Paladin Retribution) | `93142` Tempered Hauberk / Cota de Guerra Templada | `93143` Plans: Tempered Hauberk / Planos: Cota de Guerra Templada | `91227` / `31014` | `25157` (Bonebrace Hauberk) |
| `T1` | Tank (Warrior/ Paladin Protection) | `93144` Crimson Bulwark / Baluarte Carmesí | `93145` Plans: Crimson Bulwark / Planos: Baluarte Carmesí | `91228` / `31015` | `27202` (Bloodlust Buckler) |
| `T1` | Holy Paladin | `93146` Helm of the Tempered Light / Yelmo de la Luz Templada | `93147` Plans: Helm of the Tempered Light / Planos: Yelmo de la Luz Templada | `91229` / `31016` | `28175` (Ravager's Crown) |
| `T2` | DPS (Warrior, Paladin Retribution) | `93148` Anvilforged Legplates / Quijotes Forjados en Yunque | `93149` Plans: Anvilforged Legplates / Planos: Quijotes Forjados en Yunque | `91230` / `31017` | `26317` (Hero's Leggings) |
| `T2` | Tank (Warrior/ Paladin Protection) | `93150` Breastplate of the Primordial Forge / Coraza de la Forja Primigenia | `93151` Plans: Breastplate of the Primordial Forge / Planos: Coraza de la Forja Primigenia | `91231` / `31018` | `22892` (Demon Forged Breastplate) |
| `T2` | Holy Paladin | `93152` Shoulderguards of the Living Anvil / Espaldares del Yunque Vivo | `93153` Plans: Shoulderguards of the Living Anvil / Planos: Espaldares del Yunque Vivo | `91232` / `31019` | `26864` (Glorious Shoulder Pads) |

- **Slot progression and armor type:** T1 uses mail (`subclass=3`) because
  plate is not trainable until level 40; T2 uses plate (`subclass=4`). Every
  role changes armor slot from T1 to T2: DPS chest → legs, tank shield → chest,
  Holy Paladin helm → shoulders.
- **Stats:** T1 mail DPS chest `+18 Str/+16 Sta/+7 crit/+5 hit`; T1 shield
  `+14 Sta/+9 Str/+8 defense/+6 block`; T1 Holy mail helm
  `+16 Int/+12 Sta/+10 Spirit/+20 SP/+4 MP5/+4 crit`; T2 DPS legs
  `+24 Str/+20 Sta/+9 crit/+7 hit`; T2 tank chest
  `+24 Sta/+16 Str/+12 defense/+8 block/+8 dodge`; T2 Holy shoulders
  `+24 Int/+18 Sta/+14 Spirit/+28 SP/+6 MP5/+6 crit`.
- **Models:** all display IDs exist in the tracked `ItemDisplayInfo.dbc`.
- **Master NPC:** `90500` Brak Fireforge / Brak Forjafuego (Master Blacksmith
  / Maestro herrero), fixed spawn GUID `900100` on map `0` at
  `(-6084.0, -2932.0, 207.56)`, orientation `2.8`, display ID `803`, neutral
  faction `35`, `npcflag=2`, `unit_flags=2`, `AI=PassiveAI`; row in
  `creature_template`, `creature_template_model`, `creature_template_locale`
  (esES) and `creature`.
- **Quest chain (`quest_template` / `quest_template_addon`):** breadcrumb
  `91100` offers at capital trainers `5511`, `10266` and ends at the master;
  tier trials `91101` and `91102` start and end at the master.
  `MinLevel`/`RequiredSkillID`/`RequiredSkillPoints` are `30/164/150` for
  breadcrumb and T1 and `45/164/225` for T2 (`PrevQuestID` chain breadcrumb →
  T1 → T2). The trials deliver **all** patterns of their tier as fixed
  `RewardItem1..3` rewards (amount 1, no `RewardChoiceItemID*`): `91101`
  grants `93143`, `93145`, `93147`; `91102` grants `93149`, `93151`, `93153`.
  Each trial requires the tier quest item via `RequiredItemId1`. All quests
  have English `quest_template` text and esES `quest_template_locale`,
  `quest_request_items_locale` and `quest_offer_reward_locale` text.
- **Quest titles:** `91100` The Forgotten Anvil / El yunque olvidado; `91101`
  The Crimson Anvil / El yunque carmesí; `91102` The Forge of the Titans / La
  forja de los titanes. The rebalance SQL sets the two capital trainer
  `creature_template.npcflag` rows to the absolute value `83` (gossip 1 +
  questgiver 2 + trainer 16 + profession trainer 64); `creature_queststarter`
  and `creature_questender` carry the exact relations.
- **Loot and DBC rows:** `creature_loot_template` rows `(3975, 93104)` and
  `(2748, 93105)` use `Chance=100`, `MinCount=1`, `MaxCount=1`,
  `Reference=0`, `QuestRequired=0`, `LootMode=1` and `GroupId=0`. `Item.dbc`
  receives `93104`–`93105` and `93142`–`93153`, `Spell.dbc` receives
  `91227`–`91232`, `SkillLineAbility.dbc` receives `31014`–`31019`; the SQL
  file contains matching `item_dbc`, `spell_dbc` and `skilllineability_dbc`
  overlays, and the four client MPQs are updated from the tracked DBCs.
- **Crafting reagents:** all T1 alternatives use `3575`×8, `3486`×2, `1705`×1;
  all T2 alternatives use `3860`×10, `7966`×2, `4234`×2. All reagent IDs are
  existing base items; no new crafting material item is created.

## Ownership and files

Paths are relative to the repository root unless explicitly noted.

| Layer | Files / paths | Responsibility |
|---|---|---|
| World SQL | `data/sql/custom/db_world/classic_blacksmithing_recipes.sql` | New items, plan items, locales, item DBC overlay, recipe/use/proc spells, SkillLineAbility, enchantment definitions, trainer rows, endgame `npc_vendor` rows and boss plan drops |
| World SQL | `data/sql/custom/db_world/classic_blacksmithing_rebalance.sql` | Existing item stat/armor/damage updates, recipe reagent updates and Duke Hydraxis vendor-flag update for `BE06` |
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
| `item_template` / `Item.dbc` | reserved block `92200`–`92399` plus mastery IDs `93104`–`93105` and `93142`–`93153` (`93100`–`93103` retired) | active | 166 new items: original `92200`–`92311`, endgame crafted `92312`–`92329` and `92350`–`92351`, plans `92330`–`92349`, mastery quest items `93104`–`93105` and six armor/pattern pairs `93142`–`93153`; queue `92352`–`92399` |
| `spell_dbc` / `Spell.dbc` | reserved block `90200`–`90399`; used `90200`–`90344` plus mastery `91227`–`91232` (`91200`–`91203` retired) | active | 151 new spell rows in `classic_blacksmithing_recipes.sql` and both locale patches (including six armor recipes; no weapon procs); queue `90345`–`90399` |
| `skilllineability_dbc` / `SkillLineAbility.dbc` | reserved block `30200`–`30399`; used `30200`–`30331` plus mastery `31014`–`31019` (`31000`–`31001` retired) | active | 138 recipe rows in `classic_blacksmithing_recipes.sql`, tracked DBC and root patches; queue `30332`–`30399` |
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

Endgame `BE01`–`BE18` use sequential IDs: crafted item `92312 + (index - 1)`,
plan item `92330 + (index - 1)`, recipe spell `90325 + (index - 1)`, and
SkillLineAbility `30312 + (index - 1)`. The two Naxxramas-phase additions use
crafted items `92350`/`92351`, plans `92348`/`92349`, recipe spells
`90343`/`90344` and SkillLineAbility rows `30330`/`30331`. `spell_dbc` IDs `90200`–`90325`
numerically overlap existing project `creature_template` IDs `90200`–`90325`;
namespaces are independent and this is an intentional cross-domain overlap
recorded in `CUSTOM-CONTENT.md`. Existing IDs are not renumbered.

## Database contract

- World SQL files and manifest position: `classic_blacksmithing_recipes.sql`
  (item 25), `classic_blacksmithing_rebalance.sql` (item 26). Both are
  independent of the other custom SQL files, but require base
  `item_template`/`item_template_locale`, `spell_dbc`, `item_dbc`,
  `skilllineability_dbc`, `spellitemenchantment_dbc` and `trainer_spell`
  tables, `mod-individual-progression` Blacksmithing trainer templates
  616/617/618, and the base items and spells referenced by the workbook.
- `classic_blacksmithing_recipes.sql` is transactional and idempotent for its
  owned ranges: it deletes only its item range `92200`–`92351`, locale rows,
  item DBC range, new spell range `90200`–`90344`, SkillLineAbility range
  `30200`–`30331`, enchantment range, trainer rows for templates 616/617/618,
  its `npc_vendor` rows for plan items `92330`–`92351` and its
  `creature_loot_template` rows for plan items `92330`–`92347` before
  recreating them.
- Required endgame base data: `npc_vendor`, `creature_loot_template`,
  `creature_template`, existing vendors `12944`/`11536`/`15179`/`13278`/`14921`,
  boss entries `12057`/`12056`/`12017`/`14020`/`11583`/`15348`/`15339`/`15509`/
  `15299`/`15276` and existing material item IDs (including AQ20 scarabs
  `20858`/`20865` and Frozen Rune `22682`). No new material, NPC or
  spell-effect/enchantment row is added for the endgame recipes.
- `classic_blacksmithing_rebalance.sql` applies absolute idempotent `UPDATE`s
  to 76 existing `item_template` rows, inserts/updates 98 existing recipe
  `spell_dbc` rows and applies three `creature_template` updates (`13278`
  `npcflag=131` for Duke Hydraxis in `BE06`, plus `5511`/`10266` trainer
  questgiver flags `83`/`83` for mastery breadcrumbs). Existing item spell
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
| `Item.dbc` | 166 new rows `92200`–`92351`, `93104`–`93105` and `93142`–`93153` | Required on server and in both root client patches | Present in tracked `dbc/Item.dbc` and both root patches; deployment unverified |
| `Spell.dbc` | 151 new rows `90200`–`90344` and `91227`–`91232`; 98 existing recipe rows with new reagents | Required on server and client | Present in tracked bilingual `dbc/Spell.dbc` and both locale patches; deployment unverified |
| `SkillLineAbility.dbc` | 138 new rows `30200`–`30331` and `31014`–`31019` (Blacksmithing `164`) | Required on server and client | Present in tracked DBC and both root patches; deployment unverified |
| `SpellItemEnchantment.dbc` | 10 new rows `3900`–`3909` | Required on server and client | Present in tracked DBC and both root patches; deployment unverified |
| `spellitemenchantment_dbc` SQL overlay | 10 rows `3900`–`3909` | Server world-table overlay matching the DBC | Present in `classic_blacksmithing_recipes.sql`; live application pending |

- Locale coverage: `item_template_locale` esES rows for all 166 new items
  (including `Planos:` names/descriptions for the 20 endgame plans);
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
- [x] Generated SQL row/column counts checked: 166 items (152 original +
  14 mastery), 166 locales, 166 item DBC rows, 151 new spells (6 mastery armor
  recipes), 138 SkillLineAbility rows, 10 enchantment rows, 173 trainer rows,
  10 `npc_vendor` rows, 12 `creature_loot_template` rows, 76 item updates, 98
  recipe cost rows and 3 `creature_template` updates (1 vendor + 2 breadcrumb
  trainers). All boss-drop plan chances are inside the 30–50% policy band
  (30–35% implemented).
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

### Mastery validation performed

- [x] `scripts/agent/validate_profession_feature.py --spec scripts/agent/profession_specs/classic-blacksmithing-1-300.json` enforces the mastery contract: quality-4 BoP armor alternatives (ilvl 40/58, no RequiredSkill), valid display IDs in `ItemDisplayInfo.dbc`, BoP patterns (`Flags=64`) and fixed quest rewards delivering all three tier patterns, BoP class-12 quest items, 100% boss loot rows, master NPC template/model/locale/spawn, quest skill/level/chain/relations, trainer `npcflag` updates, SLA `MinSkillLineRank` 150/225, English/Spanish localized texts, and no weapon procs.
- [x] `python -m unittest discover -s scripts/tests -v` passed; `bash scripts/apply-db-world.sh --validate` passed; all four client MPQ archives validated and the two locale patches remained byte-identical.
- [ ] Live DEV application, server DBC deployment and in-game mastery checks remain pending human validation.


Pending human/live checks:

- [ ] Apply the world SQL manifest to `acore_world` twice and inspect rows and
  `worldserver` logs.
- [ ] Deploy updated server DBC files to `env/dist/bin/dbc` and test both
  regular and HD clients with `enUS`/`esES` patches.
- [ ] In-game acceptance matrix: trainer learning costs and skill-ups at
  module templates 616/617/618; endgame vendor plans (including Hydraxian
  `BE06` via Duke Hydraxis and Naxxramas-phase `BE19`/`BE20` from Argent Dawn),
  boss plan drops visible/unbound with the listed 30–35% chances and no loot
  conditions (`BE18` from Vek'lor only); crafting all 20 endgame recipes and
  their material consumption (including AQ20 scarabs and Frozen Rune), item
  stats/damage/armor/resistances, quality 4/BoE and disenchant values;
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
- Removal/rollback: delete the owned new rows/blocks (`item_template`
  `92200`–`92351`, `spell_dbc` `90200`–`90344`, `skilllineability_dbc`
  `30200`–`30331`, plan vendor/loot rows), restore tracked DBC and patch
  archives from the previous revision, and restore the 76 affected base
  `item_template` rows, the 98 modified `spell_dbc` rows and the 3 affected
  `creature_template` rows (`13278` `npcflag` vendor flag; `5511`/`10266`
  questgiver flags) from backup or inverse SQL.
  Deleting the new ID ranges alone does not revert the existing rows updated
  by `classic_blacksmithing_rebalance.sql`; no module or core patch is involved.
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
- `BE06` depends on Duke Hydraxis (`13278`) existing as a base NPC; the
  rebalance sets `npcflag=131` (gossip + questgiver + vendor). Reapply after
  base world updates and verify the vendor option in game.
- Existing deployment gaps `DEBT-004` and `DEBT-007` still apply to server DBC
  and client patch parity; see [`../debt/REGISTER.md`](../debt/REGISTER.md).

## References

- [`../CUSTOM-CONTENT.md`](../CUSTOM-CONTENT.md)
- [`../components/custom-world-sql.md`](../components/custom-world-sql.md)
- [`../components/client-assets.md`](../components/client-assets.md)
- [`data/sql/custom/db_world/classic_blacksmithing_recipes.sql`](../../../data/sql/custom/db_world/classic_blacksmithing_recipes.sql)
- [`data/sql/custom/db_world/classic_blacksmithing_rebalance.sql`](../../../data/sql/custom/db_world/classic_blacksmithing_rebalance.sql)
