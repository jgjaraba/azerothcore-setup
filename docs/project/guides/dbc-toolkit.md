# DBC toolkit

`scripts/dbc_tool.py` is the generic, standard-library-only helper for WoW
3.3.5a WDBC files. It shares its reader/writer with
`scripts/item_dbc_tool.py`, which keeps its specialized Item.dbc CLI.

Use it for collision checks, before/after comparison of tracked versus deployed
DBC files, and safe cloning of a row by first-field ID. It operates on files
only; it does not read MPQ archives or modify SQL/database rows.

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
