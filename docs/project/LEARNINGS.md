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

### Recipe design items teach a recipe without a separate teaching spell

Symptom: a vendor-bought profession design does nothing or cannot be learned
even though its recipe spell exists.

Cause: 3.3.5a profession design items are real items (`class 9`, `subclass 10`
for Jewelcrafting) with `spellid_1=483` (trigger `0`, the generic Learning
spell), `spellid_2=<recipe spell>` with `spelltrigger_2=6`, and
`RequiredSkill`/`RequiredSkillRank` equal to the profession and minimum rank.
They also need BoP binding plus `Item.dbc`/`item_dbc` rows and localized
name/description (`Boceto: …` in Spanish). Vendor-taught designs need
`RequiredReputationFaction`/rank and `npc_vendor` rows; boss-dropped designs
use zero reputation/price and `creature_loot_template` rows (`recipe_drops`).

Check: verify `Recipe.dbc`-style fields in `spell_dbc`, `npc_vendor`,
`item_template_locale` and the profession validator spec keys
`recipe_item_range`/`vendor_recipes`; base examples include items `20971` and
`21940`–`21956` and the Jewelry spec
[`profession_specs/classic-jewelry-1-300.json`](../../scripts/agent/profession_specs/classic-jewelry-1-300.json).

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

Cause: against 3.3.5a base data, normal disenchantable quality-4
armor/trinkets/rings in item-level band 61–70 use `DisenchantID=65`,
`RequiredDisenchantSkill=225` (verified on base rings such as `18543`). Items
carrying no-disenchant flags can legitimately have `(0, -1)` even in that band
(e.g. some PvP gear). Outside that band quality-4 values are not covered by
the current project rule; design items and trade materials are not
disenchantable (`0`/`-1`).

Check: `expected_disenchant` in
`scripts/agent/validate_profession_feature.py` and its unit tests cover the
verified quality-4 band and reject the old quality-1..3-only assumption.

### Adjusting existing content needs explicit rollback, not just new IDs

Symptom: removing or deleting a feature's new ID range leaves existing items
or recipes still rebalanced/modified.

Cause: `UPDATE`s to base `item_template` rows or existing recipe `spell_dbc`
rows are not reverted by deleting newly added rows. The feature contract must
document restoring affected base rows from backup or inverse SQL (and the
validator checks the existing-update allowlist, counts and rollback doc).

### Native temporary enhancements have fixed limits

`SPELL_EFFECT_ENCHANT_ITEM_TEMPORARY` (`54`) uses AzerothCore's hardcoded
3600-second default; a different duration requires a core/module change.
Native exclusivity is per item piece (the temporary enchant slot), not per
character; weapon temporary enhancements compete with poisons, sharpening
stones, oils and imbues. Document non-default rules as explicit deviations in
the feature contract.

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
