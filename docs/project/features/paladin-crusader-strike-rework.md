# Paladin Retribution: baseline Crusader Strike and Improved Crusader Strike

Status: implemented in the control repository. Server SQL, client DBC/patch
archives and the `mod-paladin-rework` module source were generated and
statically validated; live DB application, module build and in-game behavior
remain human deployment steps.

## Design contract

- **Crusader Strike (`35395`)** becomes a baseline Paladin skill learned from
  Paladin trainers at character level `6` (cost `100` copper), instead of being
  granted by a Retribution talent.
- The former Retribution Tier 8, Column 1 talent (`TalentID 1823`, the
  level-50 slot) no longer grants spell `35395`. It now grants the custom
  one-point talent **Improved Crusader Strike / Golpe de cruzado mejorado**
  (`90060`).
- While the active specialization has Improved Crusader Strike selected,
  successful Crusader Strike melee hits apply a debuff (`90061`) to the enemy:
  - increases Holy damage taken by `5%`;
  - lasts `10` seconds;
  - stacks up to `2` times (5% -> 10%);
  - successive applications refresh the 10-second duration even at 2 stacks.
- The debuff is implemented with `SPELL_AURA_MOD_DAMAGE_PERCENT_TAKEN`
  (`87`) and `SPELL_SCHOOL_MASK_HOLY` (`2`), `CumulativeAura/StackAmount = 2`;
  the core's normal aura stacking rules handle the second stack and duration
  refresh. Other schools of damage are unaffected.
- Both enUS and esES names, descriptions and aura descriptions are provided.

## Identifier allocation

| Domain | ID | Purpose |
|---|---:|---|
| `talent_dbc` / `Talent.dbc` (existing row) | `1823` | Retribution Tier 8 Column 1; `SpellRank_1` changed from `35395` to `90060` |
| `spell_dbc` / `Spell.dbc` | `90060` | Improved Crusader Strike passive talent marker (DUMMY aura) |
| `spell_dbc` / `Spell.dbc` | `90061` | Improved Crusader Strike debuff (`+5% Holy damage taken`, 10 s, max 2 stacks) |
| Existing spell | `35395` | Crusader Strike; `BaseLevel`/`SpellLevel` overridden to `6` and added to trainers |
| `spell_script_names` | — | Maps `35395` to module spell script `spell_pal_crusader_strike_improved` |

New IDs `90060` and `90061` were checked against tracked/client Spell.dbc and
existing custom SQL before allocation.

## Ownership and implementation

### Server world SQL

`data/sql/custom/db_world/paladin_retribution_crusader_strike.sql` owns the
server-side data and is registered at the end of `manifest.txt` (no ordering
dependency on other custom SQL files). It is idempotent and only touches its
own rows:

| Table | Owned rows | Effect |
|---|---|---|
| `talent_dbc` | `1823` | Full row with `SpellRank_1 = 90060` (position/flags/prereqs preserved) |
| `spell_dbc` | `35395`, `90060`, `90061` | Full-row overrides/definitions generated from the 3.3.5a field layout; `35395` gets `BaseLevel=6`, `SpellLevel=6` |
| `spell_script_names` | `(35395, spell_pal_crusader_strike_improved)` | Binds Crusader Strike to the module spell script |
| `trainer_spell` | `35395` for TrainerIds copied from canonical level-6 Paladin spell `498` | Teaches Crusader Strike at `ReqLevel=6`, `MoneyCost=100` to all Paladin trainers (including the reused Forsaken trainer IDs) |

The server uses the world DB `*_dbc` overlays (`talent_dbc`, `spell_dbc`) so
the SQL is sufficient for server data; tracked `dbc/Spell.dbc` and
`dbc/Talent.dbc` are not modified, matching the existing custom-talent
pattern.

### Module: `mod-paladin-rework`

`modules/mod-paladin-rework/` is a new AzerothCore module containing
`src/PaladinRework.cpp` and its README:

- registers spell script `spell_pal_crusader_strike_improved`;
- hooks `OnEffectHitTarget` on Crusader Strike's normalized weapon damage
  effect;
- when the caster is a player whose active specialization has talent `90060`,
  triggers debuff `90061` on the hit target using a triggered spell cast;
- does nothing without the talent, for NPC casters, or when the strike does
  not hit.

The module must be copied to `<azerothcore>/modules/mod-paladin-rework/`,
reconfigured, rebuilt and installed like `mod-warrior-rework`; the SQL
`spell_script_names` row is installed by the custom world SQL file.

### Client and tracked DBC assets

| Asset | Change |
|---|---|
| `client_patches/regular_client/patch-Z.mpq`, `hd_client/patch-Z.mpq` | `DBFilesClient\Talent.dbc` row `1823` now points to `90060`; all existing rows (including custom warrior talent `3000`) preserved |
| `client_patches/patch-enUS-Z.MPQ` | Added enUS spells `90060`, `90061`; `35395` `BaseLevel`/`SpellLevel` set to `6` |
| `client_patches/patch-esES-Z.MPQ` | Added esES spells `90060`, `90061`; `35395` `BaseLevel`/`SpellLevel` set to `6` |
| `client_patches/hd_client/patch-Z.mpq` | Same Spell.dbc updates in the combined bilingual enUS/esES table; retained all existing members/HD tables/assets |

The HD `patch-Z.mpq` remains a superset of the external HD live patch and the
previous glyph changes; all unchanged members were verified byte-identical
after repacking.

## Deployment steps (human)

1. Copy `modules/mod-paladin-rework/` into `<azerothcore>/modules/`, re-run
   CMake configure, rebuild/install `worldserver`, and restart it.
2. Apply `data/sql/custom/db_world/paladin_retribution_crusader_strike.sql`
   (or apply the full `manifest.txt`); inspect the `mysql` output for errors
   and verify the rows in `talent_dbc`, `spell_dbc`, `trainer_spell` and
   `spell_script_names`.
3. Distribute updated client patches:
   - regular client: `client_patches/regular_client/patch-Z.mpq` plus
     `client_patches/patch-enUS-Z.MPQ` or `patch-esES-Z.MPQ` for the locale;
   - HD client: `client_patches/hd_client/patch-Z.mpq` (combined bilingual
     Spell.dbc) and the matching locale archive if distributed separately.
4. Existing Paladin characters that already spent a point in talent `1823`
   under the old Crusader Strike spell may need a talent reset so the new
   talent/spell mapping is recalculated cleanly.

## Verification

Performed in the repository checkout:

- SQL parsed and range-checked against the `spell_dbc` schema; full rows
  `35395`, `90060`, `90061` and `talent_dbc` row `1823` are present.
- Client DBCs parsed and checked: `90060`/`90061` names and descriptions in
  both locales, `CumulativeAura=2`, `EffectAura_1=87`, `EffectMiscValue_1=2`,
  `EffectBasePoints_1=4`, `DurationIndex=1`, `35395` level fields `6`, and all
  other records preserved.
- All client MPQ members verified; only the intended `Talent.dbc`/`Spell.dbc`
  members changed.

Not performed here: applying SQL/rebuild on the live server, copying the
module into AzerothCore, in-game trainer/talent/debuff testing and dual-spec
tests.

## Maintenance considerations

- If canonical Paladin spell `498`/`35395` or Talent row `1823` changes in a
  future client/DB baseline, update the generated SQL/DBC rows and trainer
  reference.
- The debuff relies on the core's aura stack/refresh implementation with
  `CumulativeAura/StackAmount=2`; recheck it if the core's aura stacking code
  changes.
- The module script is bound through `spell_script_names`; if the script name
  changes, update the SQL row in the same change.
