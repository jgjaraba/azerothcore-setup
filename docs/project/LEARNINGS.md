# Durable learnings

Verified operational and engineering findings that are easy to get wrong, cost
real debugging time, or are invisible in the source tree. Each entry states the
symptom, the cause and the check that proves it.

Add an entry when a finding is verified and would save a future investigation.
Do not add an entry for a transient error, a one-off typo or anything the
repositories or the machine already answer directly.

## Runtime and lifecycle

### `status.sh` exits nonzero when the servers are stopped

`scripts/status.sh` returns a nonzero exit status to report "stopped". A
nonzero result from that script is its stopped-state answer, not a script
failure. Do not treat it as an error or retry it.

### A worldserver started outside the lifecycle scripts is invisible to them

A stale `worldserver` process that was not launched by `scripts/start.sh`
keeps port `8085`, so a subsequent `start.sh` "succeeds" while the old process
still serves clients. The result is behaviour that does not match the current
source, no output from new instrumentation, and a misleading conclusion that a
patch is broken.

Always confirm runtime identity from the live system, not from the script:
current PID and start time, listening sockets on `3724`/`8085`, and log output
produced by the current invocation. A historical line in an append-only log is
not evidence about the process that is running now.

### A worldserver assertion is not attributable without a lookup type

`ASSERT_NOTNULL_IMPL: LookupEntry(id)` names neither the lookup type nor the ID.
It cannot be attributed to custom DBC or SQL data from the message alone.
Bounded checks that *did* clear a suspected custom cause: the installed
`CreatureDisplayInfo.dbc` contained the custom display, its `CreatureModelData`
model existed, and every display ID referenced by `creature_template_model` was
present in the installed display DBC. Reach for that style of evidence instead
of guessing.

### `Console.Enable = 1` creates an unbounded log in a managed DEV run

With the effective DEV `Console.Enable = 1`, a noninteractive managed
`worldserver` keeps receiving the `AC>` prompt and its console output file grew
to ~1.8 GiB. Keep the effective DEV value at `0` for managed runs. After fixing
it, confirm the log stops growing rather than assuming the process is healthy.

### Verbose entity logging is not a debugging aid for large runs

`Logger.entities.unit=4` on a populated world produced ~12 GiB of log, almost
entirely from one high-frequency path, and buried the player events the
investigation was about. Prefer targeted instrumentation with a bounded
lifetime, and truncate the log after changing log levels.

### `acore_auth.realmlist.flag` must be `0` for a usable DEV realm

A non-zero flag (`2`, `3`) leaves authserver unable to serve the local realm:
startup fails or the realm immediately goes offline. The DEV realm is
`AzerothCore DEV` on `127.0.0.1:8085`. The flag has been observed reverting to
`3` between restarts more than once, so check it whenever authserver will not
stay up rather than assuming the previous correction persisted.

## Git and the DEV tree

### Branch before editing, in both repositories

The two repositories have different base branches: `/home/dev/azerothcore`
uses `master`, `/home/dev/azerothcore-setup` uses `main` and has no `master`
branch at all. Create and switch a feature branch in each repository you will
modify before editing. This is ordinary setup, not an approval gate — see
[`decisions/ADR-0005-minimal-autonomous-harness.md`](decisions/ADR-0005-minimal-autonomous-harness.md).

### A custom glyph spans four coordinated data layers

A WotLK glyph is not just an item row: the item (`item_template` plus an
`Item.dbc` record) casts a `SPELL_EFFECT_APPLY_GLYPH` spell whose
`EffectMiscValue` is a `GlyphProperties.dbc` ID; that row maps to the glyph
aura spell and carries the major/minor `GlyphSlotFlags`; the Inscription recipe
needs a `SkillLineAbility.dbc` row plus `trainer_spell` rows with
`ReqSkillLine=773` and the intended `ReqSkillRank`. The server can load all of
these from the world DB `*_dbc` overlay tables (`spell_dbc`,
`glyphproperties_dbc`, `skilllineability_dbc`, `item_dbc`), while the client
still needs the corresponding rows in its locale `Spell.dbc` and root
`patch-Z.mpq` tables. Missing any layer makes the item unusable, invisible or
unteachable.

### Rend's creature-type failures are bleed mechanic immunity

Rend (`SpellFamilyName` Warrior, family flag `0x20`) has spell and effect
mechanic `MECHANIC_BLEED` (`15`). Elemental/undead/mechanical and other
bleed-immune creature templates store that mechanic in their creature
immunities, and both `Unit::IsImmunedToSpell[Effect]` and
`Creature::IsImmunedToSpell[Effect]` enforce it. It is therefore not a
target-creature-type or tooltip issue and cannot be fixed with glyph spellmods
or SQL alone. `SPELL_ATTR0_CU_BYPASS_MECHANIC_IMMUNITY` bypasses mechanic
immunity but is unconditional for every caster, so a glyph-gated bypass needs a
small core check (see `features/glyph-of-magical-rend.md`).

### `spell_dbc` full-row inserts need signed `-1` values, and mysql batch mode continues after errors

Columns such as `EquippedItemClass` and `EffectBasePoints_1` in `spell_dbc` are
signed `int`; inserting the DBC unsigned representation `4294967295` fails in
strict mode with an out-of-range error. The `mysql` CLI in batch mode keeps
executing subsequent statements after an error, so a failed first `INSERT` can
leave later rows (`glyphproperties_dbc`, `item_template`, etc.) installed while
the custom `spell_dbc` rows are absent. Use `-1` for those signed fields, read
the full `mysql` output rather than only the exit status, and verify the
`spell_dbc` rows explicitly after applying SQL.

### Replacing a class talent spell touches four surfaces plus character data

Changing a talent's granted spell (for example replacing Crusader Strike
`35395` with a custom talent spell) requires: the client `Talent.dbc` row in
the patch archive, the server `talent_dbc` overlay row, the client `Spell.dbc`
entries for the new talent/debuff and any modified existing spell, and the
server `spell_dbc` overlays. Add `spell_script_names` plus a module script
when the new talent needs behavior on an existing ability (such as applying a
debuff on Crusader Strike), and update `trainer_spell` when moving an ability
out of the talent tree into trainer-taught baseline skills. Client patches and
server overlays must be deployed together.

Existing characters also require an `acore_characters` migration before the
new server starts: `Player::_LoadTalents` calls `addTalent` then
`ASSERT(talentPos)` for every `character_talent.spell`, and
`sTalentSpellPosMap` is rebuilt from the new Talent table. Any old talent
spell removed from that table (such as `35395` replaced by `90060`) leaves an
orphan row that aborts the worldserver on login. Rewrite those
`character_talent` rows to the new rank spell (preserving `specMask`) while
the old server is stopped; grant the now-baseline ability in `character_spell`
for existing eligible characters as well. A post-login talent reset cannot
fix this because login never completes.

### Talent-granted stackable auras use the DBC stack field, not a script counter

In 3.3.5 Spell.dbc, the field exposed by AzerothCore SQL as `CumulativeAura`
is the spell's `StackAmount` maximum. Setting it to `2` on a debuff aura lets
the core's normal `_TryStackingOrRefreshingExistingAura` path add a second
stack and refresh the aura duration when the same caster reapplies it at the
cap; no custom stack counter is needed in the module script.

## DBC, SQL overlays and client patches

### DBC locale slots do not match SQL `*_Lang_*` column order

Symptom: a new trainer recipe appears in the Blacksmithing trainer list, but
its name and description are blank in a Spanish (`esES`) client.

Cause: 3.3.5a DBC localized blocks have 16 slots ordered `enUS` at offset 0,
... `esES` at offset 6, ..., while AzerothCore's `*_dbc` SQL schema labels the
same 16 columns in a different order (`*_Lang_esES` is offset 9). Writing
Spanish only to the schema-labelled `*_Lang_esES` column leaves the real client
slot empty; writing only to offset 6 is not enough for server SQL overlays.

Verified field indices:

- `Spell.dbc`: `Name` starts 136, `NameSubtext` 153, `Description` 170,
  `AuraDescription` 187; enUS = start, real client esES = start + 6, SQL
  labelled `*_Lang_esES` = start + 9 (142 vs 145, 176 vs 179, 193 vs 196).
- `SpellItemEnchantment.dbc`: `Name` starts 14; enUS = 14, client esES = 20,
  SQL labelled esES = 23.

Check: use `scripts/lib/dbc_locales.py`, run
`scripts/agent/validate_profession_feature.py`, and compare against working
existing rows (`Spell.dbc` 90051/90060/90061). In tracked DBC files write only
the actual client slots (`+0` and `+6`); in SQL overlays duplicate Spanish into
both the positional client slot (`+6`) and the column labelled esES (`+9`).
Full contract: [`reference/profession-recipe-contract.md`](reference/profession-recipe-contract.md).

### An esES client hides enchantment and random-property stat lines without an esES SpellItemEnchantment name

Symptom: in a Spanish (`esES`) client, item tooltips omit random-property
statistics (e.g. "de fuerza") and permanent/temporary enhancement lines, while
temporary durations such as `(1 hora)` are still shown.

Cause: the client resolves those lines from the localized `Name` field of
`SpellItemEnchantment.dbc` (slot 6 for `esES`) and does not fall back to the
`enUS` slot. The root `patch-Z.mpq` replaces the client table, so building it
from an enUS-only table leaves every base row's `esES` slot empty (only custom
rows had Spanish names). Durations come from the item query response, not the
DBC, so they remain visible.

Check: every row except base ID `88` must have both `enUS` and `esES` names in
`dbc/SpellItemEnchantment.dbc`, and both root patches must carry that exact
file. The base Spanish names come from the 3.3.5a Spanish table (client
`Data/esES/patch-eses-3.mpq`, same 2656 base IDs with slot 6 populated for
2655 of them; row `88` is empty in every locale);
`scripts/tests/test_dbc_locales.py` guards the tracked file and both root
patches.

### An MPQ hash lookup starts at `TABLE_OFFSET`, not `HASH_A`

Symptom: an edited `patch-Z.mpq` can be read by `mpyq`, yet the client loses
previous custom content or cannot find members.

Cause: the initial hash-table slot is
`hashString(name, MPQ_HASH_TABLE_OFFSET) % table_size` followed by linear
probing. `HASH_A` and `HASH_B` are stored and compared in the entry; they are
not the probe start.

Check: validate with `scripts/mpq_tool.py validate` (uses
`scripts/lib/mpq.py` with client-semantics lookup) for every member including
`(listfile)`, compare members byte-for-byte with the tracked DBC, verify
unchanged raw blocks and hash slots, and require locale patches
(`patch-enUS-Z.mpq`/`patch-esES-Z.mpq`) to be byte-identical via
`mpq_tool.py compare --byte-identical --fail-on-diff`.

### Profession/recipe SQL and DBC must stay aligned on every layer

Symptom: content exists in SQL or DBC but an item, recipe or trainer row is
unusable or blank.

Cause: the data spans coordinated layers: `item_template` +
`item_template_locale` (`esES`) ↔ `Item.dbc`/`item_dbc`; recipe `spell_dbc`
(`Effect_1=24`, `EffectItemType_1=item`) ↔ `Spell.dbc`; one
`skilllineability_dbc` row per recipe ↔ `SkillLineAbility.dbc`;
`trainer_spell` rows for the exact trainer IDs; and for temporary enhancements
a use spell with `Effect_1=54` ↔ `SpellItemEnchantment.dbc`/overlay. New items
also need `DisenchantID`/`RequiredDisenchantSkill` derived from quality, item
level and weapon/shield vs armor rather than blindly cloned from the model item.

Check: run `python3 scripts/agent/validate_profession_feature.py --spec
scripts/agent/profession_specs/<feature>.json`; it verifies counts, ranges,
localized slots, overlay equality, reagent coherence, trainer rows,
disenchant tiers and client patch membership. Spec and contract example:
[`reference/profession-recipe-contract.md`](reference/profession-recipe-contract.md).

### Enchanting recipes are effect-53 spells with enchantment rows and scroll items

Symptom: a custom Enchanting recipe has no scroll/vellum option, applies the
wrong effect, rejects valid target items, or mutating it changes other items.

Cause: an Enchanting recipe is a `Spell.dbc` row with `Effect_1=53`,
`EffectMiscValue_1` pointing to its `SpellItemEnchantment` row, and
`EffectItemType_1` pointing to the scroll item created when cast on a vellum.
The scroll item (`class=0`, `subclass=6`, `bonding=0`, `RequiredSkill=0`) must
have `spellid_1` equal to the recipe spell. `BaseLevel` is checked in
`SpellEffects.cpp` against the target item's `RequiredLevel` (falling back to
`ItemLevel` only when `RequiredLevel=0`), and the same check also runs on the
vellum itself, so a level-restricted enchant needs a vellum whose item level
passes `BaseLevel` (Vellum III for level-55/60 gates). Changed classic effects
must clone the `SpellItemEnchantment` row and repoint only the adjusted spell
instead of editing a shared row. Copying an armor template for a weapon recipe
also copies `EffectMiscValueB_1=14`; weapon recipes need `15` (armor `14`), and
each new recipe must set its `RequiredTotemCategoryID_1` rod tier rather than
inheriting a fixed copper rod (`6` copper, `7` silver, `8` gold, `9`
truesilver, `10` arcanite, following the workbook skill thresholds). All
recipe items must remain visible to every player: do not set
`ITEM_FLAG_HIDE_UNUSABLE_RECIPE` (`0x02000000`). Boss-drop formulas are unbound
(`bonding=0`) and carry no loot `conditions`; vendor formulas are BoP
(`bonding=1`) and use `Flags=64` (`PLAYERCAST`).

Check: use the `recipe_style: "enchanting"` spec contract with
`validate_profession_feature.py` (`enchanting_recipes`, `scroll_item_range`,
`auxiliary_spells`, `existing_enchantment_clones`, `existing_formula_spells`)
and verify both spell/enchantment/scroll and locale layers; see
[`features/classic-enchanting-1-300.md`](features/classic-enchanting-1-300.md).

### Recipe design items teach a recipe without a separate teaching spell

Symptom: a vendor-bought profession design does nothing or cannot be learned
even though its recipe spell exists.

Cause: 3.3.5a profession design items are real items (`class 9`, `subclass 10`
for Jewelcrafting) with `spellid_1=483` (trigger `0`, the generic Learning
spell), `spellid_2=<recipe spell>` with `spelltrigger_2=6`, and
`RequiredSkill`/`RequiredSkillRank` equal to the profession and minimum rank.
They also need `Item.dbc`/`item_dbc` rows and localized name/description
(`Boceto: …` in Spanish), visible flags (`Flags=64`, no
`HIDE_UNUSABLE_RECIPE`), and binding according to source: vendor-taught designs
are BoP by default with `RequiredReputationFaction`/rank and `npc_vendor` rows;
boss-dropped designs are unbound (`bonding=0`), use zero reputation/price and
`creature_loot_template` rows (`recipe_drops`) without loot `conditions`.

Check: verify `Recipe.dbc`-style fields in `spell_dbc`, `npc_vendor`,
`item_template_locale` and the profession validator spec keys
`recipe_item_range`/`vendor_recipes`; base examples include items `20971` and
`21940`–`21956` and the Jewelry spec
[`profession_specs/classic-jewelry-1-300.json`](../../scripts/agent/profession_specs/classic-jewelry-1-300.json).

### Boss recipe drops use a 30–50% band and endgame epics follow the phase item-level ladder

Boss-dropped profession recipes are independent visible/unbound loot rows with
`chance` between 30% and 50%; the profession validator rejects any spec value
outside that band. Do not copy workbook 10–25% or 100% chances directly.

For Classic phase progression in Blacksmithing, Leatherworking and Tailoring,
frame quality-4 endgame recipes by item level and source/material phase using
Leatherworking as the reference ladder: 66 (P1 MC), 68 (P4 ZG), 72 (P5 AQ20),
74 (P3 BWL), 78 (P5 AQ40) and 80 (P6 Naxxramas). Leatherworking and Tailoring
each carry 15 endgame epics after the expansion (Blacksmithing 20); in these
three professions all crafted equipment is BoE (`bonding=2`) with no equip
profession requirement (Jewelry figurines and Engineering goggles/trinkets keep
their documented BoP exceptions), while recipe items remain BoP for vendors and
unbound for boss drops. Naxx-phase
recipes consume the existing Frozen Rune (`22682`) and AQ-phase recipes consume
existing AQ20/AQ40 materials; no new crafting material is added. When a feature
has non-contiguous pattern item ranges (e.g. new blocks or appended ID queues),
declare `recipe_item_ranges` and list-of-ranges `ranges` in the spec; the
validator accepts both forms.

### Shared "only one of a group" equip limits use ItemLimitCategory.dbc

Symptom: `Flags=0x80000` makes each item unique-equipped, but does not stop
equipping two different items from the same group.

Cause: a shared equip-count cap is an `ItemLimitCategory.dbc` row
(`Quantity=1`, `Name` block starts at field `1`; client enUS/esES at `1`/`7`,
SQL labelled esES at field `10`). The item points at it through
`item_template.ItemLimitCategory`, and the server overlay table is
`itemlimitcategory_dbc`; the full DBC must also be in the server DBC directory
and both root client patches.

Check: validate the new category row and overlay with
`validate_profession_feature.py` (`limit_category_items`) and
`mpq_tool.py validate --expect-member DBFilesClient/ItemLimitCategory.dbc`.

### Quality-4 disenchant values have a verified item-level band

Symptom: copying a model item's `DisenchantID`/`RequiredDisenchantSkill` to a
new quality-4 item produces wrong disenchant results.

Cause: against 3.3.5a base data, normal disenchantable quality-4 equipment
(class 2 weapons and class 4 armor/trinkets/rings) in item-level band 61–85
uses `DisenchantID=65`, `RequiredDisenchantSkill=225` (verified on base items
such as ring `18543` up to Naxxramas armor `22652`/`22661` and weapons up to
ilvl 79). Items carrying no-disenchant/PvP flags can legitimately have
`(0, -1)` even in that band. Non-equipment classes (`class=0` consumables,
design/pattern items and trade materials) are not disenchantable and must keep
`(0, -1)` regardless of quality.

Check: `expected_disenchant` in
`scripts/agent/validate_profession_feature.py` and its unit tests cover the
verified quality-4 band 61–85, non-equipment `(0, -1)` handling and reject the
old quality-1..3-only assumption.

### Permanent leg enchantments use the native effect 53 slot and an ItemLevel hook

Symptom: a new permanent leg reinforcement has no item-level restriction,
rejects eligible garments, or does not bind the enchanted item.

Cause: `SPELL_EFFECT_ENCHANT_ITEM` (`53`) applies `SpellItemEnchantment` in
`PERM_ENCHANTMENT_SLOT`, replacing any existing permanent leg enchantment
(spellthreads and other leg kits). The native item-level check compares
`Spell.BaseLevel` with the target item's `RequiredLevel` when non-zero (only
falling back to `ItemLevel` when `RequiredLevel=0`), so setting `BaseLevel` to
a garment item-level minimum rejects classic endgame pants whose `RequiredLevel`
is lower and accepts low-item-level items with a high required level. If a
true minimum `ItemLevel` is required, keep `BaseLevel=0` and bind a spell
script module through `spell_script_names` that rejects casts below the sheet
value before the effect consumes a reinforcement (requires module rebuild). If
that complication is not justified, use native `BaseLevel` against
`RequiredLevel` and cap thresholds at the classic level-60 maximum as an
explicit design relaxation (Classic Leatherworking `P073`/`P074` both use 60).
The reinforcement item's `RequiredLevel` enforces the character-level use gate;
`SpellItemEnchantment.requiredLevel` (`MinLevel`) only gates stat application
in `Player::ApplyEnchantment`. Native leg enchantments use `Flags=1`
(`ENCHANTMENT_CAN_SOULBOUND`) so the enchanted item binds. Unlike effect `54`
(`SPELL_EFFECT_ENCHANT_ITEM_TEMPORARY`), no 3600-second duration applies.

Check: validate effect `53`/`54` spell-to-enchantment references together,
keep `EquippedItemClass=4`, `EquippedItemSubclass=31`,
`EquippedItemInvTypes=128` for legs, and record explicitly whether true
`ItemLevel` gating (module/core script) or native `RequiredLevel` approximation
is implemented; see
[`features/classic-leatherworking-1-300.md`](features/classic-leatherworking-1-300.md).

### Multi-stat enhancements use parallel Effect slots in SpellItemEnchantment.dbc

A permanent or temporary enchantment can grant up to three fixed stats by
repeating the same pattern for `n = 1..3`: `Effect_n = 5`
(`SPELL_ITEM_ENCHANTMENT_TYPE_STAT`), `EffectArg_n = <ItemModType>` (for
example `5` intellect, `6` spirit, `7` stamina, `43` MP5, `45` spell power),
and `EffectPointsMin_n = EffectPointsMax_n = <value>`. Unused slots must be
zeroed. The localized enchantment `Name` (client slots `+0`/`+6`) is what the
client shows for the stat line, so it needs both enUS and esES text. The
profession validator checks these fields through the optional
`permanent_enhancements` spec key; see
[`features/classic-tailoring-1-300.md`](features/classic-tailoring-1-300.md).

### Profession filters and bag slots live in separate item_template fields

Profession bag filters are not encoded in the display or name: a container is
`class=1`, `InventoryType=18`, with `subclass` selecting the bag type (for
example mining `6`, gems `5`, engineering `4`, inscription `8`) and
`BagFamily` carrying the filter bitmask (`1024`, `512`, `128`, `16`
respectively); `ContainerSlots` carries capacity and is independent of the
reference item. Always set all four fields explicitly and validate them with
the optional `container_items` spec key; see
[`features/classic-tailoring-1-300.md`](features/classic-tailoring-1-300.md).

### Recipes above the classic cap need clamped SkillLineAbility thresholds

Symptom: recipes with minimum skill 300 still grant skill points at skill 300
after the profession cap is raised above 300.

Cause: `Player::UpdateCraftSkill` derives the gain chance from
`TrivialSkillLineRankHigh`/`Low`; setting `High = minimum + 30` leaves 300-skill
recipes orange at skill 300. Clamp `TrivialSkillLineRankHigh` to the classic
cap (300) and keep `Low < High` (e.g. `min(minimum + 10, High - 1)`); the
validator's optional `classic_skill_cap` enforces the cap.

### Adjusting existing content needs explicit rollback, not just new IDs

Symptom: removing or deleting a feature's new ID range leaves existing items
or recipes still rebalanced/modified.

Cause: `UPDATE`s to base `item_template` rows or existing recipe `spell_dbc`
rows are not reverted by deleting newly added rows. The feature contract must
document restoring affected base rows from backup or inverse SQL (and the
validator checks the existing-update allowlist, counts and rollback doc).

### Elixir/flask exclusivity, potion lockout and recipe visibility are native data contracts

Symptom: new consumables do not stack/exclude correctly, potions bypass the
3.3.5a combat lockout, or recipe items are hidden from players who should see
them.

Cause: AzerothCore implements battle/guardian elixir exclusivity through
`spell_group` groups `1` (battle) and `2` (guardian) with
`spell_group_stack_rules.stack_rule=1`; flasks must be listed in both groups.
Potion combat lockout keys off `Item::IsPotion()` (`class=0 subclass=1`) via
`Player::GetLastPotionId()`, not the spell description. BoP recipe items
(`class=9`, `bonding=1`) with a recipe in `spells[1]` are hidden from players
who already know it when the core's recipe-loot check applies.
`ITEM_FLAG_HIDE_UNUSABLE_RECIPE` (`0x02000000`) is visible filtering that only
checks the skill line, not `RequiredSkillRank`; the project contract forbids
it on recipe items so recipes stay visible to players without the profession.
Boss-drop recipe items are unbound (`bonding=0`) and carry no loot
`conditions`; restrictions to learn them remain on `RequiredSkill`,
`RequiredSkillRank` and, for specialization branches, `requiredspell`. In
native 3.3.5a, a `conditions` row (`CONDITION_SOURCE_TYPE_CREATURE_LOOT_TEMPLATE=1`,
`SourceGroup=creature loot entry`, `SourceEntry=item ID`, `CONDITION_SKILL=7`)
can gate a loot row per player in `LootItem::AllowedForPlayer`, but adding one
to a recipe drop would violate the project's all-players-visible policy.

Check: inspect `spell_group` memberships and `spell_group_stack_rules`
groups 1/2, absence of `conditions`/`HIDE_UNUSABLE_RECIPE` on recipe items and
drops, item class/subclass/bonding/spell slots, and the native core checks in
`Spell.cpp`/`LootMgr.cpp`; see `features/classic-alchemy-1-300.md`.

### Classic consumable use spells are shared; clone before rebalancing

Symptom: adjusting one classic potion/elixir changes unrelated items or
creature effects.

Cause: base 3.3.5a `item_template` rows reuse use-spell IDs across several
items (for example `440` is used by `858` and `4596`; `17531`/`17534` are
used by multiple later potions). Mutating the base spell row changes every
consumer. Follow the profession workbook rule: keep the base spell untouched,
create a private clone in the feature's reserved `spell_dbc` block with only
the desired fields changed, repoint the intended `item_template.spellid_1`
rows in the rebalance SQL, and copy any base `spell_group` memberships to the
clone (new guardian-elixir clones must also be in group `2`). New classic
consumable item rows should mirror native item-level cooldown categories
(`4`/60000 potions, `79`/3000 elixirs/flasks) even when the spell row also
carries a category.

Check: compare `item_template.spellid_1` consumers in base data, verify base
use spells are byte-identical to HEAD, and inspect the clone's `spell_group`
membership; see `features/classic-alchemy-1-300.md`.

### Native crafting yield uses `EffectBasePoints_1 + 1`

Symptom: a crafting spell creates one item when two were intended (or queries
of the trigger value disagree with the loot result).

Cause: `SPELL_EFFECT_CREATE_ITEM` (`24`) passes the spell damage value as the
created count; with `EffectDieSides_1=1` the count is
`EffectBasePoints_1 + 1`. Reagent arrays must also be contiguous from
`Reagent_1`/`ReagentCount_1` with zeroed unused slots.

Check: compare custom recipe rows against base multi-yield recipes such as
Flask of the Titans `17635` (`EffectBasePoints_1=1`) and verify with
`validate_profession_feature.py` (`recipe_effect`, reagent-contiguity checks).

### Channeled out-of-combat potion uses native attributes and aura interrupts

Symptom: a channeled "sit and drink" item either works in combat, does not
interrupt on movement/damage, or does not sit the player.

Cause: `SPELL_ATTR0_NOT_IN_COMBAT_ONLY_PEACEFUL` (`0x10000000`) blocks combat
use; `SPELL_ATTR1_IS_SELF_CHANNELED` (`0x40`) + `InterruptFlags=MOVEMENT`
(`0x1`) + Evocation-style `ChannelInterruptFlags=31756` drive the channel;
`AuraInterruptFlags` `NOT_SEATED` (`0x40000`) both auto-sits on aura apply
(`Unit::ApplyAura`) and removes the aura when standing, and the remaining
flags (`NOT_ABOVEWATER`, `MOVE`, `TAKE_DAMAGE`) cover movement/damage
cancellation.

Check: verify the flags/period/duration on the use spell row and test sitting,
standing, moving and taking damage in game; see
`features/classic-alchemy-1-300.md` (`A030` Focus Potion).

### Native temporary enhancements have fixed limits

`SPELL_EFFECT_ENCHANT_ITEM_TEMPORARY` (`54`) uses AzerothCore's hardcoded
3600-second default; a different duration requires a core/module change.
Native exclusivity is per item piece (the temporary enchant slot), not per
character; weapon temporary enhancements compete with poisons, sharpening
stones, oils and imbues. Document non-default rules as explicit deviations in
the feature contract.

### Ranged scopes use native effect 53 with a ranged-weapon mask

Permanent scope enchantments are `SPELL_EFFECT_ENCHANT_ITEM` (`53`) spells with
`EquippedItemClass=2` and `EquippedItemSubclass=262156` (ranged weapons), plus
a `SpellItemEnchantment.dbc` row (`Effect_1=5`, `EffectArg_1=20` ranged crit
rating, `EffectPointsMin/Max_1` value, `Flags=1`, `MinLevel`). The item effect
replaces any previous permanent ranged enchantment and is consumed on use.
Declare it under `scope_enchantments` in the profession spec so the validator
checks item class `7`/subclass `3`, binding `0`, `RequiredLevel`, use-spell
effect/masks and enchantment fields; see
[`features/classic-engineering-1-300.md`](features/classic-engineering-1-300.md).

### Engineering branch gates combine trainer abilities, item requiredspell and visible unbound drops

Specialization trainers use `trainer_spell.ReqAbility1` (`20222` Goblin,
`20219` Gnomish) rather than a script; branch schematics and branch trinkets
use `item_template.requiredspell` for native learn/equip/use enforcement, while
branch bombs intentionally omit it so both specialists can use them. Boss
schematic drops are visible to all players, unbound (`bonding=0`) and carry no
loot `conditions`; the branch learning restriction for schematics lives on
`item_template.requiredspell` (`20222`/`20219`). Declare trainer abilities in
`trainer_required_abilities`; do not add conditions to `recipe_drops`. See
[`features/classic-engineering-1-300.md`](features/classic-engineering-1-300.md).

### Shared engineering item cooldowns live in item_template spell categories

Shared cooldowns are driven by `item_template.spellcategory_1` and
`spellcategorycooldown_1` (not only the spell row): bombs use native category
`24`/60 s, filters use potion category `4`/60 s (normalizing the workbook's
120 s to the native protection-potion cadence), trinkets use shared `1141`/
20 s plus 120 s self cooldown except Recoil Mortar `I036` (120 s self cooldown
but bomb category `24`/60 s), signals use smoke-flare category `1168`/2 min,
Evacuation Line shares `1199`/5 min with Parachute Cloak (`10518`), and the
Maintenance Automaton shares `1193`/15 min with Field Repair Bot 74A
(`18232`). `mod-individual-progression`'s `vanilla_item_changes.sql` overrides
`10518` to a 30-min self cooldown, so reapply the Engineering rebalance after
module updates. When adding a device that must share a native cooldown, update
the existing item category/cooldown in the rebalance SQL as well as the new
item. See
[`features/classic-engineering-1-300.md`](features/classic-engineering-1-300.md).

### Profession mastery quests live in quest_template_addon and native proc data

- `quest_template` has no `RequiredSkillId`/`RequiredSkillPoints` columns in the
  current 3.3.5a AzerothCore schema used by this project; both live in
  `quest_template_addon` as `RequiredSkillID` and `RequiredSkillPoints`, together
  with `PrevQuestID`/`NextQuestID`/`AllowableClasses`. Put `MinLevel` and the
  English quest text in `quest_template`, and the Spanish Title/Details/
  Objectives in `quest_template_locale`; progress/completion dialogue belongs in
  `quest_request_items_locale` / `quest_offer_reward_locale`.
- A questgiver NPC needs the questgiver bit (`npcflag & 2`). Classic capital
  trainers can have `npcflag` 1/3/81/83 in the base data (gossip + trainer
  bits; 81 is gossip + trainer + profession trainer, 83 adds questgiver). For
  breadcrumb trainers set the absolute target value `83` (gossip 1 +
  questgiver 2 + trainer 16 + profession trainer 64) in an existing-updates
  SQL file: writing `3` would strip the trainer bits and break the trainer
  interaction. The project SQL validator rejects expression assignments in
  existing-update files because it parses scalar `UPDATE` values, so verify
  the absolute value against the live base.
- Native weapon damage procs need no script: set the item's `spellid_1` to a
  direct-damage spell (`Effect_1=2`, Fire `SchoolMask=4`), `spelltrigger_1=2`
  and `spellppmRate_1`, with `spellcharges_1=-1`. Equipped procs use
  `spelltrigger_1=1` and a passive proc aura (`Effect_1=6`, `EffectAura_1=42`,
  `EffectTriggerSpell_1`, `ProcChance`, optional `RecoveryTime` for the internal
  cooldown, `DurationIndex=21`). Absorb procs trigger `EffectAura_1=69` with
  `EffectMiscValue_1=127`; mana restores trigger `Effect_1=30`; stat buffs use
  `Aura_1=29` with `MiscValue=-1` for all five primary stats. Spell rows have
  only three effect slots, so a five-stat elixir can use one all-stats aura plus
  a triggered auxiliary spell for the remaining stats.
- A mastery pattern item is still class 9 with `spellid_2=<recipe>`,
  `spelltrigger_2=6`, `Flags=64` and `bonding=1`, but it is rewarded by a quest
  instead of vendor/drop; add its recipe spell IDs through
  `extra_recipe_spell_ranges`, add pattern IDs to `recipe_item_ranges`, and
  exclude class-12 quest items from `produced_item_ids`. Multiple armor
  alternatives per tier live in `mastery.tiers.*.alternatives`; the tier quest
  grants **all** tier patterns as fixed `RewardItem1..4` rewards (never
  `RewardChoiceItemID*`). Retired mastery IDs (`93100`–`93103`, `91200`–`91203`,
  `31000`–`31001` for the removed Blacksmithing weapons) are not reused. In Enchanting, mastery
  craft recipes use create-item effect `24` while ordinary Enchanting recipes
  keep effect `53`/scroll wording; validate the mixed modes explicitly.
- Mastery quest-item loot rows are ordinary `creature_loot_template` rows with
  `Chance=100`, `MinCount=1`, `MaxCount=1`, `Reference=0`, `QuestRequired=0`,
  `LootMode=1` and no `conditions`; do not apply the 30–50 % recipe-drop band to
  them. Master `creature_template` rows use `creature_template_model` (not old
  inline model fields), `faction=35`, `npcflag=2`, `unit_flags=2` and
  `flags_extra=2`; `creature_template_locale` supplies the esES Name/Title.
- Mastery item/spell additions are appended to the existing profession SQL and
  rebalance files, registered in the same manifest positions. The current
  item/quest/SLA overlay validator must include the new ranges and extra tables
  in each spec, and `Item.dbc`/`Spell.dbc`/`SkillLineAbility.dbc`/
  `SpellItemEnchantment.dbc` plus both root patches and both byte-identical
  locale patches must be regenerated together.

## AzerothCore internals worth knowing

### Combo points are target-bound in upstream AzerothCore

Points live on the caster `Unit` but their lifetime is gated by a raw
`Unit* m_comboTarget`. `AddComboPoints` *replaces* the pool when the target
changes, and target death, despawn or evade clears it through
`ClearComboPointHolders`. Upstream introduced this in PR #9816 to match 3.3.5
retail, where combo points belong to the target. Any player-owned behavior must
be an explicit core patch; no database, DBC or hook can express it. See
[`decisions/ADR-0004-player-owned-combo-points.md`](decisions/ADR-0004-player-owned-combo-points.md).

### `mod-playerbots` gates its "combo" stat on the combo target

`modules/mod-playerbots/src/Ai/Base/Value/StatsValues.cpp` returns `0` unless
`target->GetGUID() == bot->GetComboTargetGUID()`. After a player-owned
combo-point change this makes bot combo-point statistics read `0` between a
target switch and the next builder. It is a documented limitation, not a
regression, and the fix is one condition.

### Static module SQL and database structure are not symmetric

`mod-morphsummon` defines `601072`, `61072`–`61074` and its character table
upstream, while the project's appearance-unlock work adds its own tables, items
`91001`–`91079`, loot and gossip filtering in a local fork. Source and SQL must
be deployed together or the feature is silently absent.

### Playerbots reports "Unknown Playerbots Database Revision" from an empty table

`version_db_playerbots` is the revision table the module displays, while
`updates` is the applied-update record. An empty revision table produces that
message but does **not** prove that updates are missing. Compare update hashes
and files before concluding anything.

### Playerbots requires its own core fork

`mod-playerbots` and the Individual Progression / Character Services / Dungeon
Clear / MultiBot Bridge chain all expect a Grimfeather Playerbots fork, not
stock AzerothCore. An upstream AzerothCore update is a coordinated ecosystem
exercise, not a core-only upgrade. A module that previously compiled can stop
compiling after a module update; check the module revisions before diagnosing a
core build failure.

### `mod-individual-progression` remaps classic profession trainers to `6xx` IDs

The upstream 3.3.5a base dump and the stock AzerothCore world SQL use classic
profession trainer IDs such as Blacksmithing `58`/`59`/`60`, Leatherworking
`61`/`62`/`63` and Tailoring `72`/`73`/`74`. When
`Grimfeather/mod-individual-progression` is installed, its
`data/sql/world/base/professions.sql` defines `SET @TRAINER_ID := 600`, deletes
and recreates `trainer_spell` for the `6xx` templates and rewrites
`creature_default_trainer` to them:

- Blacksmithing (`164`): `616` Journeyman (<=75), `617` Expert (<=150), `618` Artisan (all classic recipes).
- Leatherworking (`165`): `631` Journeyman (<=75), `632` Expert (<=150), `633` Artisan (all); Akham (`16728`) maps to `632`.
- Tailoring (`197`): `636` Journeyman (<=75), `637` Expert (<=150), `638` Artisan (all); Lawrence Schneider (`1300`) maps to `636`.
- Alchemy (`171`): `611` Journeyman (<=75), `612` Expert (<=150), `613` Artisan (all classical recipes).
- Engineering (`202`): `626` Journeyman (<=75), `627` Expert (<=150), `628` Artisan (all common recipes); base specialist templates `103` Goblin (`ReqAbility1=20222`) and `109` Gnomish (`ReqAbility1=20219`) remain separate.

Jewelcrafting (`755`) trainers `111`/`112`/`113` are not remapped by that
module (its optional phasing SQL only hides them until TBC). Never treat an
upstream SQL dump as authoritative for trainer coverage: read the module's
`professions.sql` (and the live DB when reachable), distribute custom trainer
rows through `trainer_recipe_sets` by tier, and reapply the custom profession
SQL after any module update because `professions.sql` overwrites the
`trainer_spell` rows for those templates. Specialization templates
(`105`/`106`/`107`, Tailoring `108`, Engineering `103`/`109` for their branch
recipes) stay separate; declare any required branch ability with
`trainer_required_abilities`. See
[`reference/profession-recipe-contract.md`](reference/profession-recipe-contract.md)
and the Blacksmithing, Leatherworking, Tailoring and Alchemy feature documents.

### AzerothCore codestyle scans the whole tree

`apps/codestyle/codestyle-cpp.py` reports pre-existing violations in untouched
core files. For a database-only or documentation change, an unrelated codestyle
failure is not a result of the change — say so explicitly instead of treating it
as a failure of the work. The SQL linter runs under `python3`; `python` may not
exist.

## Tooling

### `shellcheck` is not installed on this VM

Validate shell scripts with `bash -n` and by running them, and do not report a
missing `shellcheck` as a pending requirement.
