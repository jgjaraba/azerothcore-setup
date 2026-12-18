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
