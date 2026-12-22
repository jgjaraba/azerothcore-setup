# ADR-0007: Client patch consolidation decisions

Status: Accepted
Date: 2026-12-18

## Context

Client customization is being reviewed for consolidation into four patches:
HD root `patch-Z.mpq`, regular root `patch-Z.mpq`, `patch-enUS-Z.mpq` and
`patch-esES-Z.mpq`. The current HD root includes an external HD Reforged asset
pack and a combined bilingual `Spell.dbc`; the locale patches contain full
locale-specific `Spell.dbc` tables.

Verified current state relevant to these decisions:

- The HD root `Spell.dbc` has 37 `SpellVisualID_1` overrides for Fire Ward,
  Frost Ward and Mana Shield pointing to `SpellVisual.dbc` rows `16683`–`16687`,
  which are absent from tracked `dbc/SpellVisual.dbc` (maximum ID `16679`) and
  from all client patch archives.
- Regular and HD root patches each contain `Textures\BakedNpcTextures\DarkRider.blp`
  with different content for the same internal path; `CreatureDisplayInfoExtra.dbc`
  record `90100` references `DarkRider.blp`.
- Tracked `dbc/Item.dbc` and both current root patches do not contain records
  `92060`–`92064`, although `forsaken_paladin_quests.sql` and
  `dbc/forsaken_paladin_item_dbc_mapping.csv` define them. The existing
  `components/client-assets.md` statement that they are present is inaccurate.

## Decision

1. Remove the 37 HD `SpellVisualID_1` overrides. Shared locale `Spell.dbc`
   tables use the base spell visuals; no HD-only spell visual IDs are included.
   The external forest troll HD textures and supporting HD creature DBC tables
   are removed from the HD root patch as part of decision 8.

2. Keep separate `DarkRider.blp` textures per root client patch because the
   human model differs between the regular client and the Project Reforged HD
   client. Both keep the same `Textures\BakedNpcTextures\DarkRider.blp` path.

3. `Item.dbc` records `92060`–`92064` are **deferred and must not be included
   for now**. Do not add them to tracked `dbc/Item.dbc` or either client patch
   until a later explicit decision is made.

4. Keep the renamed weapon-specialization talent names from the client patches
   (`Relentless Assault`, `Shattering Blows`, `Deadly Precision`). Align
   `spells_override.sql` and documentation to those names and the client
   enUS/esES descriptions; update the enUS descriptions to use `melee` instead
   of `mele`.

5. Remove the empty `CreatureDisplayInfoExtra.dbc` record `90101` from tracked
   `dbc/` and from `regular_client/patch-Z.mpq` during consolidation; it is
   absent from the HD table and has no known references.

6. Keep the `Item.dbc` records `91001`–`91079` (MorphSummon appearance-unlock
   items) in tracked `dbc/` and in both root client patches.

7. Keep `Interface\GlueXML\GlueXML.toc` and
   `Interface\GlueXML\zz_race_background.lua` exclusive to
   `hd_client/patch-Z.mpq`, because the Project Reforged character creation
   screen differs from the regular client.

8. In `hd_client/patch-Z.mpq`, keep only the Project Reforged-compatible
   `CreatureDisplayInfo.dbc` and `CreatureDisplayInfoExtra.dbc` tables (with
   project Dark Rider row `90100` merged and no empty `90101`) in addition to
   the project non-locale DBCs, shared UI/login assets, the HD `DarkRider.blp`
   and HD-only GlueXML. These two full DBC files are unavoidable because they
   carry the custom Dark Rider rows; their base rows must be refreshed from the
   current Project Reforged `patch-C.mpq` (`CreatureDisplayInfo.dbc`) and
   `patch-A.mpq` (`CreatureDisplayInfoExtra.dbc`) whenever Project Reforged
   updates its model/texture mappings, otherwise the patch overrides Reforged
   tables with stale mappings and forests trolls reference missing texture
   variations (observed as white/green untextured models). Do **not** include
   the Project Reforged forest troll textures (76
   `Character\foresttroll\male\*.blp` + 4
   `Creature\Troll\TrollSkinJungleForest*.blp`) or `CreatureModelData.dbc`:
   those belong to Project Reforged's own patch/assets and are not project
   content. Do not carry `Spell.dbc` or the HD spell visual overrides. Do not
   attempt to revert Project Reforged's forest troll model replacement at this
   time.

9. Generate one canonical bilingual `Spell.dbc` (all 49,846 rows, enUS and
   esES locale slots populated, other locale slots empty) to be used identically
   by tracked `dbc/Spell.dbc`, `patch-enUS-Z.mpq` and `patch-esES-Z.mpq`. It
   includes the project custom spells and overrides, uses base spell visuals
   (no `SpellVisualID_1` HD overrides) and restores `Death Touch` row 5 with
   correct enUS/esES data.

10. Fix the `mele` typo to `melee` in the 15 weapon-specialization enUS
    descriptions in the bilingual `Spell.dbc`, `spells_override.sql` and
    related documentation.

11. Synchronize tracked `dbc/Talent.dbc` and `dbc/CreatureDisplayInfoExtra.dbc`
    with the consolidated client state: include talent row `3000`, update talent
    `1823` `SpellRank_1` to `90060`, point display-extra `90100` to
    `DarkRider.blp`, and remove empty record `90101`.

12. Delete the four untracked old backup archives under `client_patches/`
    (`archive-patch-enUS-Z.MPQ`, `archive-patch-esES-Z.MPQ`,
    `regular_client/archive-patch-Z.mpq`, `hd_client/archive-patch-Z.mpq`) and
    remove `client_patches/loginui.lua` (and its README reference), which is no
    longer needed.

## Consequences

### Positive

- Locale patches no longer depend on unverified HD spell visual rows.
- Only project custom/spell changes are removed from the HD root; the
  Reforged-compatible `CreatureDisplayInfo`/`CreatureDisplayInfoExtra` tables
  (needed for Dark Rider rows) remain in the HD patch, while Reforged textures
  and `CreatureModelData.dbc` stay owned by Project Reforged. Both root patches
  carry project custom non-locale DBCs and shared UI assets, plus the
  per-client Dark Rider texture and HD-only GlueXML.
- Dark Rider keeps the correct texture for each client model.
- The unresolved item DBC contract is recorded explicitly instead of being
  silently changed or assumed present.

### Negative / trade-offs

- The Forsaken Paladin quest-item client contract remains incomplete while
  decision 3 is deferred: records `92060`–`92064` remain absent from
  `Item.dbc` and client patches.

## References

- `docs/project/components/client-assets.md`
- `docs/project/CUSTOM-CONTENT.md` (aggregate identifier registry; previously `CUSTOM-IDENTIFIERS.md`)
- `dbc/forsaken_paladin_item_dbc_mapping.csv`
- `data/sql/custom/db_world/forsaken_paladin_quests.sql`
- `client_patches/`
