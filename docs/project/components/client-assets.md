# Client assets

The project control repository owns client-facing customization resources:

- `dbc/` contains the managed DBC resource set.
- `client_patches/regular_client/patch-Z.mpq` is the regular-client patch.
- `client_patches/hd_client/patch-Z.mpq` is the HD-client patch.
- `addons/` contains the locally distributed Questie and AtlasLoot archives.

The root README directs users to install the patch matching their client. The
NPC creation procedure documents that server DBC files are deployed to
`~/azerothcore/env/dist/bin/dbc` and client DBC files are packaged in an MPQ.

The root README also links DungeonClear, MultiBot-Chatless, and PlayerbotManager
as companion addons, but only Questie and AtlasLoot archives are tracked here.
Their client revisions, installation state, and compatibility with installed
server modules are UNKNOWN. Dungeon Clear and MultiBot Bridge use distinct addon
protocols, so an archive name alone would not prove compatibility.

`scripts/item_dbc_tool.py` is a local utility for safely cloning Item.dbc rows
for custom item IDs; it validates the 3.3.5a WDBC layout and validates its
output after writing. Client patches and DBC files are project-owned assets,
not content maintained in the AzerothCore source checkout.

## Verified SQL contracts

Project custom world SQL requires server/client DBC and patch alignment for the
Dark Rider vendor display `90100` and raid-vendor ExtendedCost records.
`components/custom-world-sql.md` records the database-side requirements and
verification. The audit did not verify that the referenced records are currently
deployed; do not infer that from the SQL alone.

| Feature | Required data contract | Deployment status |
|---|---|---|
| Dark Rider vendors | Display/model `90100` | Unverified server DBC/client patches |
| Raid vendor inventory | Costs in `raid_gear_vendor_item.sql` | Unverified server DBC/client patches |
| Raid/transmog items | Item DBC entries `90001`–`90005` | Present in tracked `dbc/Item.dbc`; deployment unverified |
| Forsaken Paladin trainers | Current template/equipment data | Server/client DBC contract unverified |
| Forsaken Paladin quest items | Item.dbc entries `92060`–`92064` | Present in tracked `dbc/Item.dbc` and required server-side; package into both regular and HD patch-Z archives without discarding existing custom records |
| Orc Mage / Troll Warlock | `CharBaseInfo.dbc` rows `(2, 8)` and `(8, 9)`; `CharStartOutfit.dbc` rows `35`/`36` and `157`/`158` | Present in tracked DBCs and both patch-Z archives; server outfit supplied by `charstartoutfit_dbc` overlay |
| Glyph of Magical Rend | `Item.dbc` entry `90050`; `GlyphProperties.dbc` entry `9000` (`SpellID=90051`, minor); `SkillLineAbility.dbc` entry `30000` (`Spell=90053`, skill `773`); localized `Spell.dbc` entries `90051`–`90053` | Tracked DBCs updated; entries added to both regular and HD root `patch-Z.mpq` and to both `patch-enUS-Z.MPQ`/`patch-esES-Z.MPQ`; server rows also supplied by `glyph_of_magical_rend.sql` DBC overlays |
| Paladin Crusader Strike rework | `Talent.dbc` row `1823` `SpellRank_1=90060`; localized `Spell.dbc` entries `90060`–`90061` and `35395` level `6` | Root `patch-Z.mpq` Talent rows updated in regular and HD; Spell entries added in both locale archives and the HD combined bilingual table; server rows supplied by `paladin_retribution_crusader_strike.sql` overlays |
| Pending MorphSummon feature | Item DBC entries `91001`–`91079`, if retained | Unverified; not upstream behavior |

Regular and HD patch parity for these contracts has not been inspected.
The Glyph of Magical Rend change was generated in both regular/HD root
`patch-Z.mpq` and both locale `Spell.dbc` archives; unchanged members were
verified byte-identical after repacking. In-game client validation of that
glyph remains a human step.

For the regular client, the root `patch-Z.mpq` does not contain `Spell.dbc`;
distribute the matching locale archive (`patch-enUS-Z.MPQ` or
`patch-esES-Z.MPQ`) together with the root patch. The HD root `patch-Z.mpq`
contains the combined bilingual `Spell.dbc` and is self-contained for both
locales, though the matching locale archive remains safe to distribute
alongside it.

## HD client patch consolidation

`client_patches/hd_client/patch-Z.mpq` now carries the complete contents of the
live HD Reforged `Data/patch-Z.mpq` (100 members, including the HD
`CreatureModelData.dbc` and `CreatureDisplayInfo*.dbc` tables, forest troll and
troll skin textures, GlueXML race background, login-screen assets and Dark
Rider texture) plus the repository-owned `GlyphProperties.dbc` and
`SkillLineAbility.dbc` rows. The two files that differ from the external patch
are supersets rather than replacements:

- `Item.dbc` is the repository version containing every external record plus
  glyph item `90050`.
- `Spell.dbc` is a combined bilingual enUS/esES table (49,844 records) built
  from the external HD esES table's numeric/visual data (including its 37 HD
  `SpellVisualID_1` overrides), the repository enUS strings and the custom
  glyph rows `90051`–`90053` in both locale slots. Keeping it bilingual lets it
  supersede the locale patch tables without blanking the other locale.

The external `Data/patch-Z.mpq` was read only and left untouched.

## Reproducibility boundary

Tracked DBC/MPQ assets prove files are retained in the setup repository, not
their source inputs, build procedure, checksums, deployed server copy, or client
installation. Before changing an item/display/cost/addon contract, record the
server DBC and client artifact relationship and validate the applicable client
variant. See `../CUSTOM-IDENTIFIERS.md` for project identifier evidence.

**Observed server-DBC discrepancy (2026-09-20).** The tracked `dbc/Item.dbc`
contains item IDs `90001`–`90005`; the installed server copy contains neither
those IDs nor `91001`–`91079`. Their SHA-256 hashes differ, while matching world
item-template rows were observed. Client MPQ contents and client installation
remain UNKNOWN. Do not treat this as a client parity result or gameplay test.
