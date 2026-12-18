# Core source patches

`manifest.txt` is the ordered inventory of tracked core patches.
`player-owned-combo-points.patch` is pinned to base commit
`b4bbae96d3ff9fd8b85bede269cfba8ad28aad2a`; `glyph-of-magical-rend.patch` was
regenerated on 2026-12-18 against upstream master
`ff8fb08e16fbf4eb858d8f07cf6082bff80be9a4` because current immunity code wraps
the mechanic checks in `SPELL_ATTR0_CU_BYPASS_MECHANIC_IMMUNITY` guards. The
generic validate/apply/rebuild instructions below apply to every patch in the
manifest; per-patch details and manual checks follow.

Patches:

- `player-owned-combo-points.patch` — player-owned Rogue/Feral combo points.
- `glyph-of-magical-rend.patch` — lets Glyph of Magical Rend (Warrior minor
  glyph, spell `90051`) let Rend bypass creature bleed-mechanic immunity.

## Player-owned combo points (`player-owned-combo-points.patch`)

### What this changes

This patch relocates combo-point ownership from the enemy target to the player
for player-controlled Rogues and Druids in AzerothCore.

Behavior after applying:

- Combo points generated on target A are preserved when the player selects
  target B.
- Additional points generated on target B add to the same pool (capped at the
  existing WotLK maximum of 5).
- A valid Rogue or Feral finisher used on target B consumes the existing pool.
- Changing selection does not create, destroy, or duplicate combo points.
- Death, despawn, or evade of a former target does not remove the player's
  points.
- Combo points are displayed on the player's current target, limited by what
  the 3.3.5 client protocol supports.

Non-player combo-point users (Warrior Overpower reactive token, Hunter pet
Wolverine Bite, vehicle drakes, NPCs) keep their existing target-bound
semantics.

## Files changed in AzerothCore

- `src/server/game/Entities/Unit/Unit.h`
- `src/server/game/Entities/Unit/Unit.cpp`
- `src/server/game/Handlers/MiscHandler.cpp`

Key symbols:

- `Unit::HasPlayerOwnedComboPoints()` — gate for player Rogues and Druids.
- `Unit::GetComboPoints(Unit const*)` — bypasses target check for player-owned
  users.
- `Unit::AddComboPoints(Unit*, int8)` — accumulates on target switch for
  player-owned users.
- `Unit::ClearComboPoints()` — clears even when no target is present.
- `Unit::OnComboTargetRemoved()` — new lifetime handler.
- `Unit::ClearComboPointHolders()` — uses `OnComboTargetRemoved()`.
- `Unit::SendComboPoints()` — displays points on current selection for
  player-owned users.
- `WorldSession::HandleSetSelectionOpcode()` — re-sends combo points on
  selection change for player-owned users.

## Base commit

This patch was authored against:

```
b4bbae96d3ff9fd8b85bede269cfba8ad28aad2a
```

Branch: `feat/rogue-player-owned-combo-points`

## Check before applying

```bash
~/azerothcore-setup/scripts/apply-core-patches.sh --validate
```

Possible outcomes:

- `APPLIES CLEANLY` — patch is not present and can be applied.
- `ALREADY APPLIED` — patch contents are already in the working tree.
- `CONFLICT` — upstream changes overlap with the patch; manual resolution is
  required.

## Apply to a clean compatible tree

```bash
# Ensure AzerothCore is at or near the base commit.
cd /home/dev/azerothcore

# Optional: verify the patch applies without touching the tree.
~/azerothcore-setup/scripts/apply-core-patches.sh --validate

# Apply.
~/azerothcore-setup/scripts/apply-core-patches.sh
```

After applying, rebuild and reinstall worldserver (AzerothCore modules are
statically linked, so a binary rebuild is required):

```bash
cd /home/dev/azerothcore/build
cmake --build . --config RelWithDebInfo --target install -j$(nproc)
```

Then restart authserver and worldserver.

## Identify an upstream conflict

Run the validate command after updating AzerothCore:

```bash
~/azerothcore-setup/scripts/apply-core-patches.sh --validate
```

If a patch reports `CONFLICT`, inspect the conflict with:

```bash
git -C /home/dev/azerothcore apply --check \
    ~/azerothcore-setup/patches/core/player-owned-combo-points.patch
```

Resolve the conflict in a feature branch, regenerate the patch, and update
this README's base commit.

## Remove / revert

```bash
cd /home/dev/azerothcore

git apply --reverse \
    ~/azerothcore-setup/patches/core/player-owned-combo-points.patch
```

If the patch no longer applies in reverse, resolve the conflict manually or
restore the three source files from a known clean commit after preserving any
unrelated local changes.

Then rebuild and reinstall worldserver, and restart the servers.

## Validate after applying

1. Run the core codestyle linter:

   ```bash
   python3 /home/dev/azerothcore/apps/codestyle/codestyle-cpp.py
   ```

2. Build and install worldserver.

3. Start authserver/worldserver and check for startup errors.

4. In-game manual test matrices:

   **Rogue:**
   - 1 point on A → select B
   - 3 points on A → select B
   - points on A → generate more on B
   - points on A → finisher on B
   - A → B → A switching
   - former target dies
   - former target evades/despawns
   - clear selection → select new target
   - reach combo-point cap across multiple targets
   - finisher consumes all expected points
   - Premeditation / retained-point behavior
   - Rogue death/reset behavior
   - mod-playerbots Rogue behavior

   **Feral Druid:**
   - 1 point on A → select B
   - 3 points on A → select B
   - points on A → generate more on B
   - points on A → Feral finisher on B
   - A → B → A switching
   - former target dies
   - former target evades/despawns
   - clear selection → select new target
   - reach combo-point cap across multiple targets
   - finisher consumes all expected points
   - leave Cat Form → re-enter Cat Form
   - Cat → other form → Cat
   - Druid death/resurrection
   - retained-point talent/effect behavior
   - explicit-target ability/macro if applicable
   - mod-playerbots Feral behavior

## Regenerate this patch

After resolving conflicts or adjusting the implementation in AzerothCore:

```bash
cd /home/dev/azerothcore
git diff -- \
    src/server/game/Entities/Unit/Unit.h \
    src/server/game/Entities/Unit/Unit.cpp \
    src/server/game/Handlers/MiscHandler.cpp \
    > ~/azerothcore-setup/patches/core/player-owned-combo-points.patch
```

Update the base commit in this README and in
`scripts/apply-core-patches.sh` (`EXPECTED_BASE`).

## Upstream-update sensitivity

High-touch files:

- `src/server/game/Entities/Unit/Unit.cpp` — combo-point lifecycle.
- `src/server/game/Entities/Unit/Unit.h` — combo-point API.
- `src/server/game/Handlers/MiscHandler.cpp` — selection opcode.

Any upstream change that touches `m_comboTarget`, `m_comboPoints`,
`AddComboPoints`, `ClearComboPoints`, `SendComboPoints`,
`ClearComboPointHolders`, or `HandleSetSelectionOpcode` can conflict.

## Notes

- This is an intentional non-Blizzlike customization. WotLK 3.3.5 combo points
  are target-bound.
- No database schema or data change is required.
- No client patch (MPQ) is required; display uses the existing
  `SMSG_UPDATE_COMBO_POINTS` opcode.
- mod-playerbots does not require source changes to compile, but its
  `StatsValues.cpp:143` target-match check means Rogue and Feral bots will
  report zero combo points on a freshly switched target until the first builder
  lands and updates `m_comboTarget`. This is documented in ADR-0004. A one-line
  module patch (`target->GetGUID() != bot->GetComboTargetGUID() &&
  !bot->HasPlayerOwnedComboPoints()`) would remove the target-bound assumption
  if the module is ever unblocked for editing.
- The ownership gate is class-based (`CLASS_ROGUE` or `CLASS_DRUID`) rather
  than form-based, because combo-point ownership is a resource-property
  decision while Cat Form and other requirements continue to be enforced by
  ordinary spell and form validation.

## Glyph of Magical Rend (`glyph-of-magical-rend.patch`)

### What this changes

When a player Warrior has the Glyph of Magical Rend aura (`90051`) active,
Rend casts skip the target creature's `MECHANIC_BLEED` immunity. All Rend
ranks are matched through `SPELLFAMILY_WARRIOR` and family flag `0x20`.
Other immunities (school/damage, effect, aura-state, single-spell, allow-ID)
remain enforced, non-player casters are unaffected, player targets are
unaffected, and without the glyph aura Rend behaves exactly as before.

### Files changed in AzerothCore

- `src/server/game/Entities/Unit/Unit.h`
- `src/server/game/Entities/Unit/Unit.cpp`
- `src/server/game/Entities/Creature/Creature.cpp`

Key symbols: `Unit::IsRendSpellWithMagicalRendGlyph`; the
`MECHANIC_BLEED` branches in `Unit::IsImmunedToSpell`,
`Unit::IsImmunedToSpellEffect`, `Creature::IsImmunedToSpell` and
`Creature::IsImmunedToSpellEffect`.

### Base commit and companion data

Base commit: `ff8fb08e16fbf4eb858d8f07cf6082bff80be9a4` (upstream master,
2026-12-18). It includes the `SPELL_ATTR0_CU_BYPASS_MECHANIC_IMMUNITY` guards
in `Unit::IsImmunedToSpell`, `Unit::IsImmunedToSpellEffect` and
`Creature::IsImmunedToSpellEffect`; regenerating or adjusting this patch on an
older tree without those guards requires the adapted hunks.

The patch is only the behavior half of the feature. The spell IDs, glyph item,
recipe, trainer rows, DBC overlays and client patch archives are owned by
`data/sql/custom/db_world/glyph_of_magical_rend.sql`,
`dbc/{Item,GlyphProperties,SkillLineAbility}.dbc` and the client patch files;
see `docs/project/features/glyph-of-magical-rend.md`.

### Manual validation after applying

- Rebuild/install worldserver and restart; verify startup has no DBC or spell
  errors for IDs `90051`–`90053`.
- Learn the glyph item and test Rend on an elemental, an undead and a
  mechanical target: damage should apply while the glyph aura is active and
  remain immune after removing the glyph.
- Confirm Rend still cannot hit targets immune through non-bleed immunities
  (e.g. physical/school immunity or full spell immunity).
- Verify the Inscription trainer recipe appears/learns at skill 290 and crafts
  item `90050` with the intended materials.

### Regenerate this patch

```bash
cd /home/dev/azerothcore
git diff -- \
    src/server/game/Entities/Unit/Unit.h \
    src/server/game/Entities/Unit/Unit.cpp \
    src/server/game/Entities/Creature/Creature.cpp \
    > ~/azerothcore-setup/patches/core/glyph-of-magical-rend.patch
```

### Upstream-update sensitivity

High-touch files: `Unit.cpp` (`IsImmunedToSpell` / `IsImmunedToSpellEffect`),
`Unit.h` (immunity declarations) and `Creature.cpp`
(`Creature::IsImmunedToSpell` / `Creature::IsImmunedToSpellEffect`). Any
upstream change to creature immunity storage or these checks can conflict; use
`scripts/apply-core-patches.sh --validate` after updating AzerothCore.
