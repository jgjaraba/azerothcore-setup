# DBC toolkit

`scripts/dbc_tool.py` is the generic, standard-library-only helper for WoW
3.3.5a WDBC files. It shares its reader/writer with
`scripts/item_dbc_tool.py`, which keeps its specialized Item.dbc CLI.

Use it for collision checks, before/after comparison of tracked versus deployed
DBC files, and safe cloning of a row by first-field ID. It operates on files
only; it does not read MPQ archives or modify SQL/database rows. Companion
helpers cover those boundaries:

- `scripts/lib/dbc_locales.py` — verified 3.3.5a client locale slots versus SQL
  `*_Lang_*` label positions, with string-block read helpers.
- `scripts/mpq_tool.py` + `scripts/lib/mpq.py` — pure-Python MPQ inspection,
  validation, extraction, update and comparison using the client's hash lookup.
- `scripts/agent/validate_profession_feature.py` — reusable profession recipe
  contract validator driven by a JSON spec
  (`scripts/agent/profession_specs/`).

Details and the full recipe contract are in
[`../reference/profession-recipe-contract.md`](../reference/profession-recipe-contract.md).

## Commands

```bash
# Header, record count, field/record sizes and key range
python3 scripts/dbc_tool.py info dbc/Item.dbc

# Inspect selected rows with raw field indices
python3 scripts/dbc_tool.py list dbc/Item.dbc --ids 90050
python3 scripts/dbc_tool.py show dbc/Talent.dbc --id 1823

# Use a named layout where the project has verified field names
python3 scripts/dbc_tool.py show dbc/Talent.dbc --id 1823 --layout Talent.dbc
python3 scripts/dbc_tool.py show dbc/GlyphProperties.dbc --id 9000 --layout GlyphProperties.dbc
python3 scripts/dbc_tool.py show dbc/Item.dbc --id 90050 --layout Item.dbc

# Compare tracked and deployed tables; --fail-on-diff returns 1 on any diff
python3 scripts/dbc_tool.py compare dbc/Spell.dbc ~/azerothcore/env/dist/bin/dbc/Spell.dbc \
  --ids 90051-90053 --fail-on-diff

# Clone rows by first-field ID, preserving every other byte of the source row
python3 scripts/dbc_tool.py clone dbc/Item.dbc --ids 93001 --clone 90050 \
  --output /tmp/Item.dbc --dry-run
python3 scripts/dbc_tool.py clone dbc/Item.dbc --ids 93001 --clone 90050 \
  --output /tmp/Item.dbc
```

All commands accept `--json` where structured output helps scripts or agents.
`clone` also accepts `--mapping-csv` with `id`/`record_id`/`item_id` and
`clone_id` columns, `--replace`, and `--dry-run`.

## Field layouts

Without a layout, records are shown as decimal 32-bit field indices
(`[0]=...`, `[1]=...`). Built-in named layouts exist for:

- `Item.dbc`
- `Talent.dbc`
- `GlyphProperties.dbc`

A custom JSON layout can be passed as `--layout path/to/layout.json`:

```json
{
  "fields": ["ID", "Field1", "Field2"]
}
```

A layout only applies to 32-bit records. Mixed/byte-sized DBCs such as
`CharBaseInfo.dbc` are shown as `raw_hex` when no 32-bit layout applies. Named
layouts reflect only fields the project has verified; do not infer a field name
for an unfamiliar DBC from this tool alone.

## Locale layout helpers

Client DBC localized blocks and SQL `*_dbc` labels use different locale order.
For example in `Spell.dbc` the `Name` block starts at 136: enUS is 136, real
client esES is **142**, and the SQL column labelled `Name_Lang_esES` is index
145. `SpellItemEnchantment.dbc` `Name` is 14/20 in the client and 23 in the SQL
label. `ItemLimitCategory.dbc` `Name` starts at 1: client enUS/esES are 1/7 and
the SQL `Name_Lang_esES` label is 10. Use `scripts/lib/dbc_locales.py` (`dbc_locale_field`,
`sql_locale_field`, `get_localized_string`, `find_nonempty_locales`) rather
than hardcoding or inferring from SQL column names. Tracked DBC files store
Spanish only in the real client slot (`+6`); SQL overlays duplicate it into
both the positional client slot and the column labelled esES (`+9`).

## MPQ archive tooling

`scripts/mpq_tool.py` edits and validates client patch archives without
StormLib. `update` rebuilds the hash table using `TABLE_OFFSET` probing,
preserves raw file blocks of unchanged members and keeps their hash slots when
the table size does not change; output is re-opened and fully validated.

```bash
python3 scripts/mpq_tool.py info client_patches/regular_client/patch-Z.mpq
python3 scripts/mpq_tool.py list client_patches/patch-enUS-Z.mpq --json
python3 scripts/mpq_tool.py validate client_patches/regular_client/patch-Z.mpq \
  --expect-member DBFilesClient/Item.dbc
python3 scripts/mpq_tool.py extract client_patches/patch-enUS-Z.mpq \
  DBFilesClient/Spell.dbc --output /tmp/Spell.dbc
python3 scripts/mpq_tool.py update old.mpq new.mpq \
  --replace DBFilesClient/Item.dbc=dbc/Item.dbc \
  --add DBFilesClient/SpellItemEnchantment.dbc=dbc/SpellItemEnchantment.dbc
python3 scripts/mpq_tool.py compare \
  client_patches/patch-enUS-Z.mpq client_patches/patch-esES-Z.mpq \
  --byte-identical --fail-on-diff
```

`validate` checks the client-semantics `TABLE_OFFSET` lookup for every member
(including `(listfile)`), structure and decompression; any orphaned hash/block
entry is reported. `update` rejects replacing an absent member or adding an
existing one. Never write a hash table starting at `HASH_A`.

## Profession recipe validator

`scripts/agent/validate_profession_feature.py` checks a profession feature spec
against tracked SQL/DBC/MPQ assets: owned ranges/counts, idempotent DELETE
coverage, recipe→item links, reagents, SLA and trainer rows, disenchant tiers,
locale slots/duplicated SQL overlays, existing-update allowlists/values/rollback
docs, manifest order and client patch parity.

```bash
python3 scripts/agent/validate_profession_feature.py \
  --spec scripts/agent/profession_specs/classic-blacksmithing-1-300.json
```

Copy the spec shape from
[`../reference/profession-recipe-contract.md`](../reference/profession-recipe-contract.md)
for a new profession feature.

## Safety notes

- `clone` copies the complete source record byte-for-byte and replaces only the
  first four-byte ID. Validate any needed field overrides separately.
- `clone` validates its output by reopening it and checking record count, sort
  order and the unchanged string block.
- Comparing `dbc/` with the installed server DBC or a client MPQ member is
  evidence about deployment, not proof that the client or database has been
  tested in game.
- Use [`../decisions/ADR-0007-client-patch-consolidation.md`](../decisions/ADR-0007-client-patch-consolidation.md)
  and [`../components/client-assets.md`](../components/client-assets.md) before
  changing server/client DBC contracts.

## Tests

```bash
python3 -m unittest discover -s scripts/tests -v
```
