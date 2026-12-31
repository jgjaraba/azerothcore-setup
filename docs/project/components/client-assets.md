# Client assets

The project control repository owns client-facing customization resources:

- `dbc/` contains the managed DBC resource set.
- `client_patches/regular_client/patch-Z.mpq` is the regular-client root patch.
- `client_patches/hd_client/patch-Z.mpq` is the Project Reforged HD-client root patch.
- `client_patches/patch-enUS-Z.mpq` and `client_patches/patch-esES-Z.mpq` are
  the shared locale patches (identical in content, each carrying the canonical
  bilingual `Spell.dbc`).
- `addons/` contains the locally distributed Questie and AtlasLoot archives.

The root README directs users to install the root patch matching their client
plus the locale patch matching their locale. The content-authoring guide
([`../guides/adding-custom-content.md`](../guides/adding-custom-content.md))
documents that server DBC files are deployed to
`~/azerothcore/env/dist/bin/dbc`, client DBC files are packaged in an MPQ
under `DBFilesClient`, and custom textures under `Textures\BakedNpcTextures`.

The root README also links DungeonClear, MultiBot-Chatless, and PlayerbotManager
as companion addons, but only Questie and AtlasLoot archives are tracked here.
Their client revisions, installation state, and compatibility with installed
server modules are UNKNOWN. Dungeon Clear and MultiBot Bridge use distinct addon
protocols, so an archive name alone would not prove compatibility.

`scripts/item_dbc_tool.py` is a local utility for safely cloning Item.dbc rows
for custom item IDs; it validates the 3.3.5a WDBC layout and validates its
output after writing. `scripts/dbc_tool.py` is the generic sibling for
inspecting, listing, comparing and cloning WDBC files, with shared
reader/writer code in `scripts/lib/wdbc.py`; see
[`../guides/dbc-toolkit.md`](../guides/dbc-toolkit.md). Client patches and DBC
files are project-owned assets, not content maintained in the AzerothCore
source checkout.

Locale handling has dedicated helpers in `scripts/lib/dbc_locales.py`: 3.3.5a
client DBC blocks use enUS at offset 0 and esES at offset 6 (`Spell.dbc` Name
136/142, Description 170/176, AuraDescription 187/193;
`SpellItemEnchantment.dbc` Name 14/20; `ItemLimitCategory.dbc` Name 1/7),
while SQL `*_Lang_esES` columns are offset 9 in the schema label order.
Tracked DBC files carry Spanish only in the real client slot; SQL overlays
duplicate it into both the positional slot and the `*_Lang_esES` column.

Client archives are edited and checked with `scripts/mpq_tool.py` and
`scripts/lib/mpq.py`, which start hash probing at `TABLE_OFFSET` (not
`HASH_A`), preserve unchanged raw members/hash slots, and validate every listed
member including `(listfile)`. Profession recipe features are validated with
`scripts/agent/validate_profession_feature.py` and a spec under
`scripts/agent/profession_specs/`; see
[`../reference/profession-recipe-contract.md`](../reference/profession-recipe-contract.md).

## Verified SQL contracts

Project custom world SQL requires server/client DBC and patch alignment for the
Dark Rider vendor display `90100` and raid-vendor ExtendedCost records.
`components/custom-world-sql.md` records the database-side requirements and
verification. The audit did not verify that the referenced records are currently
deployed; do not infer that from the SQL alone.

| Feature | Required data contract | Deployment status |
|---|---|---|
| Dark Rider vendors | Display/model `90100` | Present in tracked `dbc/CreatureDisplayInfo.dbc`/`CreatureDisplayInfoExtra.dbc` and both root patches; deployment unverified |
| Raid vendor inventory | Costs in `raid_gear_vendor_item.sql` | Present in tracked `dbc/ItemExtendedCost.dbc` and both root patches; deployment unverified |
| Raid/transmog items | Item DBC entries `90001`–`90005` | Present in tracked `dbc/Item.dbc` and both root patches; deployment unverified |
| Dungeon currencies and vendor costs | `Item.dbc` entries `90010`–`90035`; `ItemExtendedCost.dbc` rows `97010`–`97035`, the unused `98010`–`98035`/`99010`–`99034` rows and the Reins row `99035` | Present in tracked `dbc/Item.dbc` and `dbc/ItemExtendedCost.dbc`; root-patch parity was not re-audited during the inventory consolidation; deployment unverified |
| Forsaken Paladin trainers | Current template/equipment data | Server/client DBC contract unverified |
| Forsaken Paladin quest items | Item.dbc entries `92060`–`92064` | **Absent** from tracked `dbc/Item.dbc` and both root patches; inclusion deferred by ADR-0007 decision 3 |
| Orc Mage / Troll Warlock | `CharBaseInfo.dbc` rows `(2, 8)` and `(8, 9)`; `CharStartOutfit.dbc` rows `35`/`36` and `157`/`158` | Present in tracked DBCs and both root patches; server outfit supplied by `charstartoutfit_dbc` overlay |
| Glyph of Magical Rend | `Item.dbc` entry `90050`; `GlyphProperties.dbc` entry `9000` (`SpellID=90051`, minor); `SkillLineAbility.dbc` entry `30000` (`Spell=90053`, skill `773`); `Spell.dbc` entries `90051`–`90053` | Present in tracked DBCs, both root patches and the canonical bilingual `Spell.dbc`/locale patches; server rows also supplied by `glyph_of_magical_rend.sql` overlays |
| Paladin Crusader Strike rework | `Talent.dbc` row `1823` `SpellRank_1=90060`; `Spell.dbc` entries `90060`–`90061` and `35395` level `6` | Present in tracked DBCs, both root patches and the canonical bilingual `Spell.dbc`/locale patches; server rows supplied by `paladin_retribution_crusader_strike.sql` overlays |
| Classic Blacksmithing 1–300 | `Item.dbc` entries `92200`–`92351` (132 crafted/utility items and 20 endgame plans); `SkillLineAbility.dbc` entries `30200`–`30331`; `SpellItemEnchantment.dbc` entries `3900`–`3909`; `Spell.dbc` entries `90200`–`90344` (new: 112 original + 10 use + 3 aura + 20 endgame recipes) and 98 existing recipe rows with updated reagents | Present in tracked DBCs, both root patches (non-locale DBCs including full `SpellItemEnchantment.dbc`) and the canonical bilingual `Spell.dbc`/both locale patches; server rows supplied by `classic_blacksmithing_recipes.sql` and `classic_blacksmithing_rebalance.sql`; deployment unverified |
| Classic Jewelry 1–300 | `Item.dbc` entries `92400`–`92494` (74 crafted items, 21 designs); `SkillLineAbility.dbc` entries `30400`–`30473`; `ItemLimitCategory.dbc` entry `100` (`Quantity=1`); `Spell.dbc` entries `90400`–`90473` and 38 existing recipe rows with updated reagents | Present in tracked DBCs, both root patches (including full `ItemLimitCategory.dbc`) and the canonical bilingual `Spell.dbc`/both locale patches; server rows supplied by `classic_jewelry_recipes.sql` and `classic_jewelry_rebalance.sql`; deployment unverified |
| Classic Leatherworking 1–300 | `Item.dbc` entries `92500`–`92595` and `93000`–`93005` (77 crafted items, 25 patterns); `SkillLineAbility.dbc` entries `30500`–`30576`; `SpellItemEnchantment.dbc` entries `4000`–`4007`; `Spell.dbc` entries `90500`–`90584` and 37 existing recipe rows with updated reagents | Present in tracked DBCs, both root patches (including full `SpellItemEnchantment.dbc`) and the canonical bilingual `Spell.dbc`/both locale patches; server rows supplied by `classic_leatherworking_recipes.sql` and `classic_leatherworking_rebalance.sql`; deployment unverified |
| Classic Tailoring 1–300 | `Item.dbc` entries `92600`–`92696` (69 crafted items, 28 patterns); `SkillLineAbility.dbc` entries `30600`–`30668`; `SpellItemEnchantment.dbc` entries `4100`–`4108`; `Spell.dbc` entries `90600`–`90677` and 33 existing recipe rows with updated reagents | Present in tracked DBCs, both root patches (including full `SpellItemEnchantment.dbc`) and the canonical bilingual `Spell.dbc`/both locale patches; server rows supplied by `classic_tailoring_recipes.sql` and `classic_tailoring_rebalance.sql`; deployment unverified |
| Classic Alchemy 1–300 | `Item.dbc` entries `92700`–`92774` (57 crafted consumables, 18 formulas); `SkillLineAbility.dbc` entries `30700`–`30756` and 33 existing rows with `MinSkillLineRank` updates; `Spell.dbc` entries `90800`–`90931` (57 recipes, 57 use spells, 18 private use-spell clones for adjusted existing items), 33 existing recipe rows with updated reagents/yield (24 distinct from base); base use spells unchanged | Present in tracked DBCs, both root patches and the canonical bilingual `Spell.dbc`/both locale patches; server rows supplied by `classic_alchemy_recipes.sql` and `classic_alchemy_rebalance.sql`; deployment unverified |
| Classic Engineering 1-300 | `Item.dbc` entries `92800`-`92873` (56 crafted items, 18 schematics); `SkillLineAbility.dbc` entries `30800`-`30855`; `SpellItemEnchantment.dbc` entries `4200`-`4201`; `Spell.dbc` entries `91000`-`91081` (56 recipes, 26 use spells) and 29 existing recipe rows with updated reagents/yield; maintenance automaton uses existing display `14379` | Present in tracked DBCs, both root patches (including full `SpellItemEnchantment.dbc`) and the canonical bilingual `Spell.dbc`/both locale patches; server rows supplied by `classic_engineering_recipes.sql` and `classic_engineering_rebalance.sql`; deployment unverified |
| Classic Enchanting 1-300 | `Item.dbc` entries `92900`-`92976` (48 scrolls, 29 formulas); `SkillLineAbility.dbc` entries `30900`-`30947` and 40 existing rows with `MinSkillLineRank` updates; `SpellItemEnchantment.dbc` entries `4300`-`4361` (48 new enchantments, 14 private clones); `Spell.dbc` entries `91100`-`91150` (48 recipes, 3 school power auras) and 40 existing rows with updated reagents/`BaseLevel`/clone repoints/descriptions | Present in tracked DBCs, both root patches (including full `SpellItemEnchantment.dbc`) and the canonical bilingual `Spell.dbc`/both locale patches; server rows supplied by `classic_enchanting_recipes.sql` and `classic_enchanting_rebalance.sql`; deployment unverified |
| Classic profession mastery (leveling) | `Item.dbc` entries `93104`–`93169` (26 crafted BoP items, 26 BoP patterns, 14 class-12 quest items; `93100`–`93103` retired); `Spell.dbc` entries `91204`–`91240` (26 mastery recipes and 11 proc/use/effect spells; `91200`–`91203` retired); `SkillLineAbility.dbc` entries `31002`–`31027` (`31000`–`31001` retired); `SpellItemEnchantment.dbc` entries `4400`–`4401`; master NPC templates use existing `CreatureDisplayInfo.dbc` displays `803`, `1882`, `1276`, `1562`, `6882`, `1543`, `15505` | Present in tracked DBCs, both root patches (including full `SpellItemEnchantment.dbc`) and the canonical bilingual `Spell.dbc`/both locale patches; server rows supplied by the seven `classic_*_recipes.sql` mastery blocks; deployment unverified |
| MorphSummon | Item DBC entries `91001`-`91079` | Retained in tracked `dbc/Item.dbc` and both root patches (ADR-0007 decision 6); gameplay contract unverified |

## Consolidated client patch layout

`regular_client/patch-Z.mpq` and `hd_client/patch-Z.mpq` contain the same
project non-locale DBC set (`CharBaseInfo`, `CharStartOutfit`, `GlyphProperties`,
`Item`, `ItemExtendedCost`, `ItemLimitCategory`, `SkillLineAbility`,
`SpellItemEnchantment`, `Talent`) and the same
login-screen UI/music assets. They differ in:

- `Textures\BakedNpcTextures\DarkRider.blp`: different texture variant per
  client because the human model differs between regular and Project Reforged.
- `Interface\GlueXML\GlueXML.toc` and
  `Interface\GlueXML\zz_race_background.lua`: HD only, because the Project
  Reforged character creation screen differs.
- `CreatureDisplayInfo.dbc` and `CreatureDisplayInfoExtra.dbc`: HD uses the
  current Project Reforged tables (sourced from client `patch-C.mpq` and
  `patch-A.mpq`, refreshed on Project Reforged updates) with project Dark Rider
  row `90100` merged and no empty `90101`; regular uses the baseline tables
  (also with Dark Rider row `90100`, no `90101`). The HD tables must not be
  replaced with baseline tables or stale Reforged snapshots: overriding them
  makes Project Reforged NPCs such as forest trolls render untextured when
  model/texture mappings change.

Both root patches omit `Spell.dbc`, and the HD root does not carry
`CreatureModelData.dbc` or forest troll textures: those are Project Reforged
assets managed by its own patch/client content, not project custom content.
Do not attempt to revert Project Reforged's forest troll model replacement at
this time.

`patch-enUS-Z.mpq` and `patch-esES-Z.mpq` are byte-identical copies of the
canonical bilingual `Spell.dbc`: all records with enUS and esES locale
slots populated and other locale slots empty, project custom spells/overrides
(including Jewelry recipes `90400`–`90473`, Leatherworking recipes/use spells
`90500`–`90584`, Tailoring recipes/use spells `90600`–`90677`, Alchemy recipes,
use spells and private existing-item use-spell clones `90800`–`90931`,
Engineering recipes/use spells `91000`–`91081`, Enchanting recipes/dummy
school-power auras `91100`–`91150`, mastery recipes/effect spells
`91204`–`91240`, and the
38 Jewelry plus 37 Leatherworking plus 33 Tailoring plus 33 Alchemy plus 29
Engineering rebalanced recipe reagent/yield arrays plus 40 Enchanting adjusted
enchantment rows with updated reagents/`BaseLevel`/description and 14 private
enchantment-clone repoints; the 18 Alchemy adjusted item effects live in the
private clones `90914`–`90931` and leave base use spells untouched; the 2
Engineering item cooldown changes live in SQL only),
base spell visuals (the 37 HD `SpellVisualID_1` overrides were
removed), `Death Touch` row 5 restored in both locales, and the 15
weapon-specialization names/descriptions aligned with `spells_override.sql`
(`mele` corrected to `melee`). The same file is tracked as `dbc/Spell.dbc`
for the server.

Tracked `dbc/Talent.dbc` (893 rows, including talent `3000` and row `1823`
pointing to `90060`) and `dbc/CreatureDisplayInfoExtra.dbc` (row `90100`
pointing to `DarkRider.blp`, empty row `90101` removed) are synchronized with
the root patches. Tracked `dbc/Item.dbc` contains the Alchemy items
`92700`–`92774`, the Engineering items/schematics `92800`–`92873`, the
Enchanting scrolls/formulas `92900`–`92976` and the mastery items
`93104`–`93169` in addition to the earlier custom items and still omits
`92060`–`92064` pending ADR-0007 decision 3. Tracked
`dbc/SkillLineAbility.dbc` contains the Alchemy rows `30700`–`30756` and the 33
updated existing Alchemy `MinSkillLineRank` values, the Engineering rows
`30800`–`30855`, the Enchanting rows `30900`–`30947`, the mastery rows
`31002`–`31027` plus 40 updated existing `MinSkillLineRank` values; both root
patches carry the full table.
Tracked `dbc/ItemLimitCategory.dbc` contains the new `100` (`Burning Forge
Rings` / `Anillos de la Forja Ardiente`) row and both root patches carry the
full table. Tracked `dbc/SpellItemEnchantment.dbc` contains the Blacksmithing
temporary rows `3900`–`3909`, the Leatherworking permanent leg reinforcement
rows `4000`–`4007`, the Tailoring permanent leg spellthread rows `4100`–`4108`,
the Engineering ranged scope rows `4200`–`4201`, the Enchanting rows
`4300`–`4361` and the mastery weapon-oil/scroll rows `4400`–`4401`; both root
patches carry the full table. The
full table is bilingual: every base row carries both `enUS` and
`esES` names — except base ID `88`, which has no name in any locale — with
base Spanish names sourced from the 3.3.5a locale `SpellItemEnchantment.dbc`
(e.g. the client's `Data/esES/patch-eses-3.mpq`), and the custom rows carry
both locales too. Do not rebuild it from an enUS-only table: an `esES` client
renders blank enchantment and random-property stat lines when the `esES` name
slot is empty.

## Reproducibility boundary

Tracked DBC/MPQ assets prove files are retained in the setup repository, not
their source inputs, build procedure, checksums, deployed server copy, or client
installation. Before changing an item/display/cost/addon contract, record the
server DBC and client artifact relationship and validate the applicable client
variant. See `../CUSTOM-CONTENT.md` for project identifier evidence and
`../decisions/ADR-0007-client-patch-consolidation.md` for the consolidation
decisions.

**Historical server-DBC discrepancy (2026-09-20).** An earlier read-only audit
observed that the tracked `dbc/Item.dbc` and the installed DEV server copy
differed, including the absence of `90001`–`90005` and `91001`–`91079` on the
server copy. Tracked DBCs were later regenerated/consolidated; server deployment
and in-game client validation remain human steps and must be revalidated.
