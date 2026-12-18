# Glyph of Magical Rend

Status: implemented in the control repository. Server SQL, tracked DBCs, client
patch archives and the core patch were generated and statically validated; live
DB application, core rebuild and in-game behavior remain human deployment
steps.

## Design contract

- **Glyph:** Warrior minor glyph, item `90050`, name `Glyph of Magical Rend`
  (enUS) / `Glifo de Desgarro mágico` (esES).
- **Effect:** while the glyph aura is active, the Warrior's Rend ability also
  affects creature targets that are normally immune to bleed effects
  (elementals, undead, mechanicals and other bleed-immune creature types).
- The bypass applies to every Rend rank through the Warrior family mask
  (`SPELLFAMILY_WARRIOR`, `SpellFamilyFlags[0] & 0x20`) and only to the
  `MECHANIC_BLEED` mechanic (`15`). Other immunities — school/damage immunity,
  effect immunity, aura-state immunity, single-spell immunity and `ALLOW_ID`
  restrictions — remain intact.
- Only creature targets are affected. Without the active glyph aura, Rend's
  immunity behavior is unchanged.
- **Recipe:** Inscription (`773`) glyph recipe spell `90053`, learnable from
  Inscription trainers at required skill `290` (`trainer_spell.ReqSkillRank =
  290`; `SkillLineAbility` difficulty thresholds `305`/`295`, i.e. required
  290 and difficulty 290/295/300/305). Training cost is `19000` copper
  (1g 90s). The recipe creates item `90050` from 1x Ethereal Ink (`43124`) and
  1x Heavy Parchment (`39501`) with the Virtuoso Inking Set tool category
  (`121`).
- Both enUS and esES names and descriptions are provided for the glyph item,
  the glyph/apply spells and the Inscription recipe.

## Identifier allocation

| Domain | ID | Purpose |
|---|---:|---|
| `item_template` / `Item.dbc` | `90050` | Glyph of Magical Rend minor glyph item |
| `spell_dbc` / `Spell.dbc` | `90051` | Passive marker aura checked by the core patch |
| `spell_dbc` / `Spell.dbc` | `90052` | On-use `SPELL_EFFECT_APPLY_GLYPH` item spell |
| `spell_dbc` / `Spell.dbc` | `90053` | Inscription recipe spell (`Create Item`) |
| `glyphproperties_dbc` / `GlyphProperties.dbc` | `9000` | Minor glyph (`GlyphSlotFlags=1`), `SpellID=90051`, icon `3113` |
| `skilllineability_dbc` / `SkillLineAbility.dbc` | `30000` | Skill line `773` row for recipe `90053` |

The numeric overlap between item `90050` and the `90050`–`90053` spell block
is intentional and harmless: database and DBC domains are distinct. These IDs
were checked against the tracked world SQL, tracked DBCs and client patch
tables before allocation.

## Ownership and implementation

### Server world SQL

`data/sql/custom/db_world/glyph_of_magical_rend.sql` is the canonical owner of
all server-side data and is registered in `manifest.txt` (last entry; it has no
ordering dependency on the other custom SQL files). It is idempotent and only
deletes/recreates its own rows:

| Table | Rows | Source |
|---|---|---|
| `spell_dbc` | `90051`, `90052`, `90053` | Cloned from canonical `58367`, `58399`, `57156`; full rows generated from the 3.3.5a field layout |
| `glyphproperties_dbc` | `9000` | Minor glyph, aura spell `90051`, icon `3113` |
| `skilllineability_dbc` | `30000` | Skill `773`, spell `90053`, difficulty `305`/`295` |
| `item_dbc` | `90050` | Item `16/1`, display `58843` (minor glyph icon) |
| `item_template` | `90050` | Cloned from canonical minor Warrior glyph `43395`; overrides entry, name, `spellid_1` (`90052`), description, `VerifiedBuild` |
| `item_template_locale` | `90050` esES | `Glifo de Desgarro mágico` |
| `trainer_spell` | `90053` | Rows copied from canonical Inscription recipe `57156` (`TrainerId` 119/120/121 in the baseline data); `ReqSkillRank=290`, `ReqSkillLine=773`, `MoneyCost=19000` |

The server uses the `*_dbc` world tables as DBC overlays, so applying this SQL
is sufficient on the server even if the installed `bin/dbc` files are not
refreshed. The tracked DBC files below are kept aligned for deployment and
client packaging.

### Core patch

`patches/core/glyph-of-magical-rend.patch` is listed in
`patches/core/manifest.txt`. It was regenerated on 2026-12-18 against upstream
master `ff8fb08e16fbf4eb858d8f07cf6082bff80be9a4` (whose immunity checks carry
the `SPELL_ATTR0_CU_BYPASS_MECHANIC_IMMUNITY` guards) and touches:

- `src/server/game/Entities/Unit/Unit.h`
- `src/server/game/Entities/Unit/Unit.cpp`
- `src/server/game/Entities/Creature/Creature.cpp`

It adds `Unit::IsRendSpellWithMagicalRendGlyph(caster, spellInfo)`, which is
true only for a player caster with aura `90051` active and a Warrior-family
spell carrying Rend's family flag `0x20`. The four bleed-mechanic immunity
checks used by spell targeting/hit handling
(`Unit::IsImmunedToSpell`, `Unit::IsImmunedToSpellEffect`,
`Creature::IsImmunedToSpell`, `Creature::IsImmunedToSpellEffect`) skip the
`MECHANIC_BLEED` immunity for such casts. The bypass is deliberately narrow:
it does not set `SPELL_ATTR0_CU_BYPASS_MECHANIC_IMMUNITY` on Rend (which would
affect every Warrior) and does not touch other mechanics or schools.

Applying the patch requires rebuilding/reinstalling the static worldserver
binary and restarting the server (see `patches/core/README.md`).

### Client and tracked DBC assets

| Asset | Change |
|---|---|
| `dbc/Item.dbc` | Added item `90050`, cloned from `43395` (class `16`, subclass `1`, display `58843`) |
| `dbc/GlyphProperties.dbc` | Added row `9000` to the complete 3.3.5a table (363 records) |
| `dbc/SkillLineAbility.dbc` | Appended row `30000` |
| `client_patches/regular_client/patch-Z.mpq` | Replaced `DBFilesClient\Item.dbc`; added `DBFilesClient\GlyphProperties.dbc` and `DBFilesClient\SkillLineAbility.dbc` |
| `client_patches/hd_client/patch-Z.mpq` | Integrated the complete live HD `Data/patch-Z.mpq` content (HD DBCs, forest troll/troll skins, GlueXML race background, login assets) plus repository glyph rows; `Item.dbc` is the superset with `90050`, and `Spell.dbc` is a combined bilingual enUS/esES HD table with rows `90051`–`90053` |
| `client_patches/patch-enUS-Z.MPQ` | Replaced `DBFilesClient\Spell.dbc` with enUS rows `90051`–`90053` |
| `client_patches/patch-esES-Z.MPQ` | Replaced `DBFilesClient\Spell.dbc` with esES rows `90051`–`90053` |

The custom `Spell.dbc` rows are intentionally kept out of tracked
`dbc/Spell.dbc` (matching existing custom spells `90000`/`90001`): server spell
definitions are supplied by the `spell_dbc` SQL overlay, regular/locale clients
use the locale patch archives, and the HD root patch carries the combined
bilingual `Spell.dbc`. All unchanged archive members were verified
byte-for-byte preserved.

## Deployment steps (human)

1. Apply the core patch on the live AzerothCore checkout (`scripts/apply-core-patches.sh`
   or `git apply patches/core/glyph-of-magical-rend.patch`), rebuild/install and
   restart the servers.
2. Apply `glyph_of_magical_rend.sql` to `acore_world` (or apply the full
   `manifest.txt` with `scripts/apply-db-world.sh`). Run it twice to confirm
   idempotency and verify `trainer_spell` has rows for `90053`.
3. Distribute the updated client patch archives:
   - regular client: `client_patches/regular_client/patch-Z.mpq` and
     `client_patches/patch-enUS-Z.MPQ` or `patch-esES-Z.MPQ` depending on locale;
   - HD client: `client_patches/hd_client/patch-Z.mpq` (self-contained for both
     locales via its combined bilingual `Spell.dbc`) together with the matching
     locale `patch-enUS-Z.MPQ` / `patch-esES-Z.MPQ` if distributing the locale
     archives separately.

## Verification

Performed in this repository checkout:

- Generated SQL, DBC files and client patch archives were parsed/round-trip
  validated; all expected rows/strings are present in both enUS and esES, and
  unchanged archive members match the original bytes.
- The HD `patch-Z.mpq` was checked as a superset of the external live
  `Data/patch-Z.mpq`: all 100 external members are present (98 byte-identical,
  `Item.dbc` and `Spell.dbc` verified as supersets), plus the two repository
  glyph DBC tables.
- The core patch applies cleanly to the pinned base files (`git apply --check`).
- Manifest entries were checked for exact coverage of the new SQL and core
  patch files.

Not performed here (live/human steps): applying SQL to the live database,
building the core, restarting servers, learning the recipe in game and testing
Rend against bleed-immune and non-bleed-immune creatures in both locales.

## Maintenance considerations

- If the canonical glyph aura/apply/recipe templates (`58367`, `58399`,
  `57156`) or minor glyph item `43395` change in a future DB/DBC baseline,
  re-check the cloned rows and the item template clone source.
- Rend ranks are matched by `SPELLFAMILY_WARRIOR` and family flag `0x20`; new
  Warrior spells sharing that flag would also be treated as Rend.
- The core patch touches the general immunity check functions; an upstream
  update to `Unit.cpp`, `Unit.h` or `Creature.cpp` can conflict and should be
  revalidated with `scripts/apply-core-patches.sh --validate`.
- The client patch archives contain full replacement tables for
  `GlyphProperties.dbc` and `SkillLineAbility.dbc`. If a future client patch
  changes those canonical tables, merge the custom rows instead of replacing
  them with an outdated copy.
