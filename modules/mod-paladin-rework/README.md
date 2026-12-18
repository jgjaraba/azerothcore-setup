# mod-paladin-rework

Small AzerothCore WotLK module for the custom Paladin Retribution rework.

## Implemented feature

### Improved Crusader Strike / Golpe de cruzado mejorado

The module expects the custom client/server data from
`data/sql/custom/db_world/paladin_retribution_crusader_strike.sql`:

- `TalentID 1823` (Retribution Tier 8, Column 1) now grants spell `90060`
  instead of `35395`.
- `SpellID 90060` — visible one-point talent marker (`Improved Crusader Strike`).
- `SpellID 90061` — debuff applied by Crusader Strike: increases the target's
  Holy damage taken by 5% for 10 seconds, stacks up to 2 times and refreshes
  its duration on reapplication.
- `SpellID 35395` — Crusader Strike is now a baseline Paladin ability taught
  by the Paladin trainers at level 6.

The module registers the spell script `spell_pal_crusader_strike_improved` for
Crusader Strike (`35395`) through the `spell_script_names` row shipped in the
SQL file above. On a successful melee hit from a player whose active
specialization has talent `90060`, the script triggers debuff `90061` on the
target. The core aura stacking logic handles the two stacks and refreshes the
10-second duration on subsequent applications.

## Installation

1. Stop the old `worldserver` before applying the database migration; no
   characters may remain online or log in during the switch.
2. Copy this directory into:

       <azerothcore>/modules/mod-paladin-rework/

3. Re-run the existing CMake configure step, then rebuild and install the
   `worldserver` binary (static modules are linked into the binary).
4. Apply the `acore_characters` migration from
   `data/sql/custom/db_characters/paladin_retribution_crusader_strike.sql`.
   It converts existing `character_talent` rows for old spell `35395` to
   `90060` (preventing a `Player::_LoadTalents` assertion on login) and grants
   baseline `35395` to existing Paladins of level 6 or higher. This file is
   not part of `apply-db-world.sh` and must be run manually against
   `acore_characters` (see the SQL header for the exact command and checks).
5. Apply `data/sql/custom/db_world/paladin_retribution_crusader_strike.sql`
   (or the project manifest) to `acore_world`; it installs the talent/spell
   overrides, the `spell_script_names` row and the trainer rows.
6. Start the updated `worldserver` and distribute the matching client
   patches.

## Verification

- Trainer: a level 6 Paladin can learn **Crusader Strike** from any Paladin
  trainer (including the Forsaken Paladin trainers using the reused trainer
  IDs).
- Retribution tree: at the old Crusader Strike slot, **Improved Crusader
  Strike** appears instead; spending a point there does not grant spell
  `35395` twice.
- With the talent selected, each successful Crusader Strike hit applies the
  debuff; a second hit reaches 2 stacks; further hits refresh the 10-second
  timer; removing the talent stops new applications.
- Without the talent, Crusader Strike still deals damage but does not apply
  the Holy-vulnerability debuff.
- Test with dual spec switching, target death/despawn, and an immune target to
  confirm no unexpected applications.
