#!/usr/bin/env python3
"""Generic WoW 3.3.5a WDBC inspection, comparison and cloning helper.

Examples:
    python3 scripts/dbc_tool.py info dbc/Item.dbc
    python3 scripts/dbc_tool.py list dbc/Item.dbc --ids 90050 --layout Item.dbc
    python3 scripts/dbc_tool.py show dbc/Talent.dbc --id 1823
    python3 scripts/dbc_tool.py compare dbc/Spell.dbc installed/Spell.dbc --ids 90060-90061
    python3 scripts/dbc_tool.py clone dbc/Item.dbc --ids 93001 --clone 90050 --output /tmp/Item.dbc --dry-run
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

from lib.wdbc import (
    DBCError,
    DBCFile,
    clone_records,
    field_diff_indices,
    parse_id_spec,
    read_dbc,
    unpack_record,
    write_dbc,
)

BUILTIN_LAYOUTS: dict[str, list[str]] = {
    "item.dbc": [
        "ID",
        "Class",
        "Subclass",
        "SoundOverrideSubclass",
        "Material",
        "DisplayID",
        "InventoryType",
        "SheatheType",
    ],
    "talent.dbc": [
        "ID",
        "TabID",
        "TierID",
        "ColumnIndex",
        *[f"SpellRank_{index}" for index in range(1, 10)],
        "PrereqTalent_1",
        "PrereqTalent_2",
        "PrereqTalent_3",
        "PrereqRank_1",
        "PrereqRank_2",
        "PrereqRank_3",
        "Flags",
        "RequiredSpellID",
        "CategoryMask_1",
        "CategoryMask_2",
    ],
    "glyphproperties.dbc": [
        "ID",
        "SpellID",
        "GlyphSlotFlags",
        "SpellIconID",
    ],
}


def load_layout(path: Path, name: str | None) -> list[str] | None:
    if not name:
        candidate = path.name.lower()
        return BUILTIN_LAYOUTS.get(candidate)
    layout_path = Path(name)
    if layout_path.exists():
        data = json.loads(layout_path.read_text(encoding="utf-8"))
        fields = data.get("fields") if isinstance(data, dict) else data
        if not isinstance(fields, list) or not all(isinstance(x, str) for x in fields):
            raise DBCError(f"{name}: layout must be a list of field names")
        return fields
    fields = BUILTIN_LAYOUTS.get(name.lower(), BUILTIN_LAYOUTS.get(Path(name).name.lower()))
    if fields is None:
        raise DBCError(
            f"Unknown layout {name!r}; use a JSON layout file or one of: "
            + ", ".join(sorted(BUILTIN_LAYOUTS))
        )
    return fields


def validate_layout_for_file(dbc: DBCFile, layout: list[str] | None, path: Path) -> None:
    if layout is None:
        return
    if dbc.header.record_size % 4 != 0:
        raise DBCError(
            f"{path}: Named layouts require 32-bit records; this DBC has "
            f"record_size={dbc.header.record_size}"
        )
    words = dbc.header.record_size // 4
    if len(layout) != words:
        raise DBCError(
            f"{path}: layout has {len(layout)} fields but records contain "
            f"{words} 32-bit fields"
        )


def formatted_fields(raw: bytes, layout: list[str] | None) -> dict | list | dict[str, str]:
    if len(raw) % 4 != 0:
        if layout is not None:
            raise DBCError(
                "Named layouts require 32-bit records; this DBC has byte/mixed records"
            )
        return {"raw_hex": raw.hex()}
    values = unpack_record(raw)
    if layout is None:
        return list(values)
    if len(layout) != len(values):
        raise DBCError(
            f"Layout has {len(layout)} fields but record has {len(values)} fields"
        )
    return dict(zip(layout, values))


def record_json(key: int, raw: bytes, layout: list[str] | None) -> dict:
    return {"id": key, "fields": formatted_fields(raw, layout)}


def emit_json(payload: dict) -> None:
    print(json.dumps(payload, indent=2, ensure_ascii=False))


def cmd_info(args: argparse.Namespace) -> int:
    dbc = read_dbc(args.dbc)
    keys = [key for key, _ in dbc.records]
    duplicate_count = len(keys) - len(set(keys))
    layout = load_layout(args.dbc, args.layout)
    validate_layout_for_file(dbc, layout, args.dbc)
    payload = {
        "file": str(args.dbc),
        "magic": "WDBC",
        "records": dbc.header.record_count,
        "fields": dbc.header.field_count,
        "record_size": dbc.header.record_size,
        "string_block_size": dbc.header.string_block_size,
        "first_field_min": min(keys) if keys else None,
        "first_field_max": max(keys) if keys else None,
        "first_field_duplicates": duplicate_count,
        "sorted_by_first_field": keys == sorted(keys),
        "layout": layout,
    }
    if args.json:
        emit_json(payload)
    else:
        print(f"File:              {args.dbc}")
        print("Magic:             WDBC")
        print(f"Records:           {payload['records']}")
        print(f"Fields:            {payload['fields']}")
        print(f"Record size:       {payload['record_size']} bytes")
        print(f"String block:      {payload['string_block_size']} bytes")
        if keys:
            print(
                f"Min/Max first key: {payload['first_field_min']} / "
                f"{payload['first_field_max']}"
            )
        print(f"First-key dups:    {duplicate_count}")
        print(f"Sorted:            {payload['sorted_by_first_field']}")
        if layout:
            print("Layout:            " + ", ".join(layout))
    return 0


def selected_records(dbc: DBCFile, specs: list[str]) -> list[tuple[int, bytes]]:
    if not specs:
        return list(dbc.records)
    wanted = parse_id_spec(specs)
    return [(key, raw) for key, raw in dbc.records if key in wanted]


def cmd_list(args: argparse.Namespace) -> int:
    dbc = read_dbc(args.dbc)
    layout = load_layout(args.dbc, args.layout)
    validate_layout_for_file(dbc, layout, args.dbc)
    rows = selected_records(dbc, args.ids)
    total = len(rows)
    if args.limit and args.limit > 0:
        rows = rows[:args.limit]
    if args.json:
        emit_json(
            {
                "file": str(args.dbc),
                "layout": layout,
                "total_matching": total,
                "returned": len(rows),
                "records": [record_json(key, raw, layout) for key, raw in rows],
            }
        )
        return 0

    for key, raw in rows:
        fields = formatted_fields(raw, layout)
        if layout:
            pairs = ", ".join(f"{name}={value}" for name, value in fields.items())
        elif isinstance(fields, dict):
            pairs = f"raw_hex={fields['raw_hex']}"
        else:
            pairs = ", ".join(f"[{index}]={value}" for index, value in enumerate(fields))
        print(f"{key}: {pairs}")
    if args.limit and total > args.limit:
        print(f"... {total - args.limit} more record(s); use --limit 0 for all")
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    dbc = read_dbc(args.dbc)
    layout = load_layout(args.dbc, args.layout)
    validate_layout_for_file(dbc, layout, args.dbc)
    matches = [(key, raw) for key, raw in dbc.records if key == args.id]
    if not matches:
        raise DBCError(f"{args.dbc}: record ID {args.id} not found")
    if args.json:
        emit_json(
            {
                "file": str(args.dbc),
                "id": args.id,
                "layout": layout,
                "matches": [record_json(key, raw, layout) for key, raw in matches],
            }
        )
        return 0
    if len(matches) > 1:
        print(f"{len(matches)} records share first-field value {args.id}")
    for key, raw in matches:
        fields = formatted_fields(raw, layout)
        print(f"Record first-field value: {key}")
        if layout:
            for name, value in fields.items():
                print(f"  {name}: {value}")
        elif isinstance(fields, dict):
            print(f"  raw_hex: {fields['raw_hex']}")
        else:
            for index, value in enumerate(fields):
                print(f"  [{index}]: {value}")
    return 0


def cmd_compare(args: argparse.Namespace) -> int:
    left = read_dbc(args.left)
    right = read_dbc(args.right)
    if (
        left.header.field_count != right.header.field_count
        or left.header.record_size != right.header.record_size
    ):
        raise DBCError(
            "Cannot compare DBC files with different field counts or record sizes: "
            f"left=({left.header.field_count}, {left.header.record_size}), "
            f"right=({right.header.field_count}, {right.header.record_size})"
        )
    layout = load_layout(args.left, args.layout) or load_layout(args.right, args.layout)
    validate_layout_for_file(left, layout, args.left)
    left_map = left.id_map(require_unique=True)
    right_map = right.id_map(require_unique=True)
    wanted = parse_id_spec(args.ids) if args.ids else None

    all_ids = set(left_map) | set(right_map)
    if wanted is not None:
        all_ids &= wanted

    added = sorted((set(right_map) - set(left_map)) & all_ids)
    removed = sorted((set(left_map) - set(right_map)) & all_ids)
    changed: list[dict] = []
    for key in sorted(set(left_map) & set(right_map) & all_ids):
        if left_map[key] == right_map[key]:
            continue
        indices = field_diff_indices(left_map[key], right_map[key])
        item = {"id": key, "field_indices": indices}
        if layout:
            item["fields"] = {
                layout[index]: {
                    "left": unpack_record(left_map[key])[index],
                    "right": unpack_record(right_map[key])[index],
                }
                for index in indices
            }
        changed.append(item)

    has_diff = bool(added or removed or changed)
    payload = {
        "left": str(args.left),
        "right": str(args.right),
        "layout": layout,
        "added": added,
        "removed": removed,
        "changed": changed,
    }
    if args.json:
        emit_json(payload)
    else:
        print(f"Left:    {args.left} ({left.header.record_count} records)")
        print(f"Right:   {args.right} ({right.header.record_count} records)")
        print(f"Added:   {len(added)}" + (f" ({', '.join(map(str, added[:20]))})" if added else ""))
        print(f"Removed: {len(removed)}" + (f" ({', '.join(map(str, removed[:20]))})" if removed else ""))
        print(f"Changed: {len(changed)}")
        for item in changed[:50]:
            if "fields" in item:
                details = ", ".join(
                    f"{name}: {values['left']} -> {values['right']}"
                    for name, values in item["fields"].items()
                )
            elif item["field_indices"]:
                details = "fields " + ", ".join(map(str, item["field_indices"]))
            else:
                details = "raw record changed"
            print(f"  {item['id']}: {details}")
        if len(changed) > 50:
            print(f"  ... {len(changed) - 50} more changed record(s)")

    if args.fail_on_diff and has_diff:
        return 1
    return 0


def mapping_from_csv(path: Path) -> dict[int, int]:
    mapping: dict[int, int] = {}
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames:
            raise DBCError(f"{path}: CSV has no header")
        id_column = next(
            (name for name in ("id", "record_id", "item_id") if name in reader.fieldnames),
            None,
        )
        if id_column is None or "clone_id" not in reader.fieldnames:
            raise DBCError(
                f"{path}: CSV needs an id/record_id/item_id column and clone_id"
            )
        for row in reader:
            mapping[int(row[id_column], 0)] = int(row["clone_id"], 0)
    return mapping


def cmd_clone(args: argparse.Namespace) -> int:
    dbc = read_dbc(args.dbc)
    mapping: dict[int, int] = {}
    if args.ids:
        if args.clone is None:
            raise DBCError("--clone is required when --ids is used")
        for record_id in parse_id_spec(args.ids):
            mapping[record_id] = args.clone
    if args.mapping_csv:
        mapping.update(mapping_from_csv(args.mapping_csv))
    if not mapping:
        raise DBCError("Nothing to clone: use --ids/--clone or --mapping-csv")

    result = clone_records(dbc, mapping, replace_existing=args.replace)
    output = args.output or args.dbc.with_name(args.dbc.stem + "_patched.dbc")
    output_records = None
    if not args.dry_run:
        written = write_dbc(output, dbc.header, result.records, dbc.string_block)
        output_records = written.header.record_count
    payload = {
        "source": str(args.dbc),
        "output": None if args.dry_run else str(output),
        "dry_run": bool(args.dry_run),
        "requested_ids": len(mapping),
        "added": result.added,
        "replaced": result.replaced,
        "skipped": result.skipped,
        "output_records": output_records,
    }
    if args.json:
        emit_json(payload)
        return 0
    if args.dry_run:
        print("Dry run:             no file written")
    else:
        print(f"Output:              {output}")
        print(f"Output records:      {output_records}")
    print(f"Source:              {args.dbc}")
    print(f"Requested IDs:       {len(mapping)}")
    print(f"Added:               {len(result.added)}")
    print(f"Replaced:            {len(result.replaced)}")
    print(f"Skipped existing:    {len(result.skipped)}")
    if result.skipped:
        preview = ", ".join(map(str, result.skipped[:20]))
        if len(result.skipped) > 20:
            preview += ", ..."
        print(f"Skipped IDs:         {preview}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Inspect, compare and clone WoW 3.3.5a WDBC files."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    info = sub.add_parser("info", help="Show DBC header and record summary")
    info.add_argument("dbc", type=Path)
    info.add_argument("--layout", help="Built-in layout name or JSON layout file")
    info.add_argument("--json", action="store_true")
    info.set_defaults(func=cmd_info)

    list_cmd = sub.add_parser("list", help="List records and raw/layout fields")
    list_cmd.add_argument("dbc", type=Path)
    list_cmd.add_argument("--ids", action="append", default=[], metavar="SPEC")
    list_cmd.add_argument("--layout", help="Built-in layout name or JSON layout file")
    list_cmd.add_argument("--limit", type=int, default=20, help="0 means no limit")
    list_cmd.add_argument("--json", action="store_true")
    list_cmd.set_defaults(func=cmd_list)

    show = sub.add_parser("show", help="Show all records with a first-field ID")
    show.add_argument("dbc", type=Path)
    show.add_argument("--id", required=True, type=lambda value: int(value, 0))
    show.add_argument("--layout", help="Built-in layout name or JSON layout file")
    show.add_argument("--json", action="store_true")
    show.set_defaults(func=cmd_show)

    compare = sub.add_parser("compare", help="Compare two DBC files by first-field ID")
    compare.add_argument("left", type=Path)
    compare.add_argument("right", type=Path)
    compare.add_argument("--ids", action="append", default=[], metavar="SPEC")
    compare.add_argument("--layout", help="Built-in layout name or JSON layout file")
    compare.add_argument("--json", action="store_true")
    compare.add_argument(
        "--fail-on-diff",
        action="store_true",
        help="Return exit code 1 when any record was added, removed or changed",
    )
    compare.set_defaults(func=cmd_compare)

    clone = sub.add_parser("clone", help="Clone first-field IDs from existing rows")
    clone.add_argument("dbc", type=Path)
    clone.add_argument("--ids", action="append", default=[], metavar="SPEC")
    clone.add_argument("--clone", type=lambda value: int(value, 0))
    clone.add_argument("--mapping-csv", type=Path)
    clone.add_argument("--output", "-o", type=Path)
    clone.add_argument("--replace", action="store_true")
    clone.add_argument("--dry-run", action="store_true")
    clone.add_argument("--json", action="store_true")
    clone.set_defaults(func=cmd_clone)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        return args.func(args)
    except (DBCError, ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
