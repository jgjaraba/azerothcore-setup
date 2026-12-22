# Raid and dungeon gear vendors

Status: implemented in the control repository and registered in the world SQL
manifest. Live deployment, vendor placement, client visuals and purchases
remain human validation steps.

## Design contract

The project adds **Dark Rider / Jinete Oscuro** vendors that exchange
raid- and dungeon-specific currencies for classic encounter gear:

- **Raids:** four vendors, one each for Molten Core (`90002`), Blackwing Lair
  (`90003`), Temple of Ahn'Qiraj (`90004`) and classic Naxxramas (`90005`).
  Their catalogs contain 428 vendor rows in total.
- **Dungeons:** 26 routes or wings, each with its own currency
  (`90010`–`90035`), NPC (`90300`–`90325`) and catalog. The catalogs contain
  928 vendor rows representing 927 distinct items; one item appears on two
  vendors.
- All vendors use the custom display `90100`, neutral stationary behavior,
  repair/gossip/vendor services and localized dialogue. Raid and dungeon
  dialogue/text/menu IDs are separate (`92000`–`92003` and `92100`–`92125`).
- The catalogs reuse canonical items. They do not create hundreds of new item
  templates; the only new item templates are the currencies.

The player-facing catalogue and the full identifier allocation live in
[`../CUSTOM-CONTENT.md`](../CUSTOM-CONTENT.md).

## Ownership and install order

Each group follows the same dependency order in `manifest.txt`:

```text
<group>_vendor.sql       currency item templates
<group>_vendor_npc.sql   NPC templates, models, text, spawns
<group>_vendor_item.sql  npc_vendor catalogs
<group>_vendor_loot.sql  guaranteed boss/chest rewards
```

- **Raid files:** `raid_gear_vendor.sql`, `raid_gear_vendor_npc.sql`,
  `raid_gear_vendor_item.sql`, `raid_gear_vendor_loot.sql`.
- **Dungeon files:** `dungeon_gear_vendor.sql`, `dungeon_gear_vendor_npc.sql`,
  `dungeon_gear_vendor_item.sql`, `dungeon_gear_vendor_loot.sql`.

The SQL creates the database-side items, NPCs, dialogue, inventories and
loot; it does not create the required server/client DBC records. See
[`../components/custom-world-sql.md`](../components/custom-world-sql.md) for
per-file behavior, rerun concerns and verification details.

## Currency and purchase contract

- Raid and dungeon currencies are bind-on-pickup, non-sellable epic items,
  stackable to 200 and flagged `2048`.
- Raid vendors reuse specific `ItemExtendedCost` rows. The tracked DBC values
  resolve to the curio prices shown in the player inventory; the IDs are
  recorded in `CUSTOM-CONTENT.md`.
- Dungeon vendors normally charge **2 dungeon curios** per item through
  `ItemExtendedCost` rows `97010`–`97035`. The Deathcharger's Reins entry on the
  Stratholme: Undead Quarter vendor (`90325`) instead uses **`99035`**, worth
  **10** Undead curios. Rows `98010`–`98035` and `99010`–`99034` exist in the
  tracked DBC but are not consumed by the current catalogs.
- The raid catalog uses the extended-cost rows for the four curio types; the
  dungeon catalogs use one cost row per route plus the Reins exception.

## Reward distribution

- Raid curios are guaranteed drops from selected bosses and encounter chests:
  Molten Core bosses and Majordomo's chest, Blackwing Lair bosses, Ahn'Qiraj
  encounters and Naxxramas bosses/chest supplied by Individual Progression.
- Dungeon curios drop once for each eligible player from the final boss of
  each route, at 100% with fixed quantity 1. Shared loot-table constraints are
  respected; a missing shared table or loot ID causes the reward insert to be
  skipped and reported by the SQL diagnostics rather than silently inventing a
  drop.
- The item flag enables individual loot behavior. Do not describe the drops as
  automatic currency delivery: the project item templates use `BagFamily = 0`,
  even though an older comment mentioned a currency bag.
- The catalog scope is named boss/rare/summoned-encounter equipment, bags and
  quivers, dropped recipes and unique encounter drops. Generic trash/world
  drops, quest-only rewards, keys, ammunition, materials, merchant recipes,
  tribute/Knot caches and later-expansion items are excluded.

## NPC placement validation

The dungeon NPC SQL places the 26 vendors on exterior maps `0` or `1` near
their intended entrances. The positions are defined by the SQL and have not
been certified visually in every client/VMAP state; use the following checklist
when validating a deployment:

1. Apply `dungeon_gear_vendor.sql`, `dungeon_gear_vendor_npc.sql` and
   `dungeon_gear_vendor_item.sql` in order, then
   `dungeon_gear_vendor_loot.sql`; restart **worldserver**. Display `90100`
   and the relevant server/client DBC records must be installed, and purchases
   require matching `ItemExtendedCost` records.
2. Enter with a GM account and use `.gm on` while inspecting positions.
3. Use `.go creature <spawn GUID>` one at a time. The command takes the spawn
   GUID, not the template ID.
4. Check that each NPC stands on the ground, renders completely, is reachable,
   offers gossip/vendor interaction and does not block a doorway or trigger a
   dungeon portal. Repeat access checks with `.gm off` in a safe area.
5. If a position needs adjustment, capture the desired position with `.gps`
   and record the NPC template ID and spawn GUID before editing the SQL.

| Dungeon / wing | NPC | Spawn GUID / command |
|---|---:|---|
| Ragefire Chasm | 90300 | `.go creature 900010` |
| Wailing Caverns | 90301 | `.go creature 900011` |
| The Deadmines | 90302 | `.go creature 900012` |
| Shadowfang Keep | 90303 | `.go creature 900013` |
| Blackfathom Deeps | 90304 | `.go creature 900014` |
| The Stockade | 90305 | `.go creature 900015` |
| Gnomeregan | 90306 | `.go creature 900016` |
| Razorfen Kraul | 90307 | `.go creature 900017` |
| Scarlet Monastery: Graveyard | 90308 | `.go creature 900018` |
| Scarlet Monastery: Library | 90309 | `.go creature 900019` |
| Scarlet Monastery: Armory | 90310 | `.go creature 900020` |
| Scarlet Monastery: Cathedral | 90311 | `.go creature 900021` |
| Razorfen Downs | 90312 | `.go creature 900022` |
| Uldaman | 90313 | `.go creature 900023` |
| Zul'Farrak | 90314 | `.go creature 900024` |
| Maraudon | 90315 | `.go creature 900025` |
| The Temple of Atal'Hakkar | 90316 | `.go creature 900026` |
| Blackrock Depths | 90317 | `.go creature 900027` |
| Lower Blackrock Spire | 90318 | `.go creature 900028` |
| Upper Blackrock Spire | 90319 | `.go creature 900029` |
| Dire Maul: East | 90320 | `.go creature 900030` |
| Dire Maul: West | 90321 | `.go creature 900031` |
| Dire Maul: North | 90322 | `.go creature 900032` |
| Scholomance | 90323 | `.go creature 900033` |
| Stratholme: Living Quarter | 90324 | `.go creature 900034` |
| Stratholme: Undead Quarter | 90325 | `.go creature 900035` |

Placement notes from the earlier coordinate review: the two Blackrock Spire
vendors share the exterior access area; Maraudon uses the orange entrance;
Uldaman and Gnomeregan use their main entrances; Dire Maul East uses its
western courtyard access; the two Stratholme vendors stand at different
entrances. Those positions were checked against server coordinates and access
volumes but **not visually verified in game**, and VMAP collision maps were not
available to certify ground, walls or visibility. Treat the SQL coordinates as
the source of truth rather than maintaining a second coordinate table here.

## Known limitations

- The old `raid_gear_vendor_loot.sql` comment about `BagFamily = 8192` is not
  active behavior; the created items use `BagFamily = 0`.
- Naxxramas curio loot depends on Individual Progression's custom Naxxramas
  creature/gameobject identifiers. Updating that module may invalidate the
  loot IDs.
- The transmog loot customization and the raid/dungeon vendor systems are
  separate currency systems; `transmog_currency_loot.sql` uses the Mark's own
  display `40753` and does not reference the Dark Rider display `90100` or its
  NPCs.
