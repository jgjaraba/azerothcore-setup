#!/usr/bin/env python3
"""Inspect, validate and safely update WoW 3.3.5a MPQ patch archives.

This tool uses the standard-library-only MPQ reader/writer in
``scripts/lib/mpq.py``.  Unlike ad-hoc archive writers it rebuilds the hash
table with the client's ``TABLE_OFFSET`` linear-probing start index, verifies
every listed member through that lookup path, preserves raw blocks of unchanged
members and keeps their hash slots when the table size is unchanged.

Examples:
    python3 scripts/mpq_tool.py info client_patches/regular_client/patch-Z.mpq
    python3 scripts/mpq_tool.py list client_patches/patch-enUS-Z.mpq --json
    python3 scripts/mpq_tool.py validate client_patches/regular_client/patch-Z.mpq \
        --expect-member DBFilesClient/Item.dbc
    python3 scripts/mpq_tool.py update old.mpq new.mpq \
        --replace DBFilesClient/Item.dbc=dbc/Item.dbc \
        --add DBFilesClient/SpellItemEnchantment.dbc=dbc/SpellItemEnchantment.dbc
    python3 scripts/mpq_tool.py extract patch.mpq DBFilesClient/Spell.dbc \
        --output /tmp/Spell.dbc
    python3 scripts/mpq_tool.py compare patch-enUS-Z.mpq patch-esES-Z.mpq \
        --byte-identical --fail-on-diff
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT_DEFAULT = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))

from lib.mpq import (  # noqa: E402
    MPQArchive,
    MPQError,
    UpdateReport,
    normalize_name,
    update_archive,
)


def emit(payload: dict[str, Any], *, as_json: bool) -> None:
    if as_json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return
    for key, value in payload.items():
        if isinstance(value, (list, dict)):
            print(f"{key}: {json.dumps(value, ensure_ascii=False)}")
        else:
            print(f"{key}: {value}")


def parse_member_file(spec: str, option: str) -> tuple[str, Path]:
    if "=" not in spec:
        raise ValueError(f"{option} expects MEMBER=PATH, got {spec!r}")
    member, path_text = spec.split("=", 1)
    member = normalize_name(member.strip())
    path = Path(path_text)
    if not member:
        raise ValueError(f"{option}: empty archive member name")
    if not path.is_file():
        raise ValueError(f"{option}: local file not found: {path}")
    return member, path


def cmd_info(args: argparse.Namespace) -> int:
    archive = MPQArchive(args.archive)
    payload = {
        "archive": str(args.archive),
        "header": {
            "header_size": archive.header.header_size,
            "archive_size": archive.header.archive_size,
            "format_version": archive.header.format_version,
            "sector_size_shift": archive.header.sector_size_shift,
            "hash_table_offset": archive.header.hash_table_offset,
            "block_table_offset": archive.header.block_table_offset,
            "hash_table_entries": archive.header.hash_table_entries,
            "block_table_entries": archive.header.block_table_entries,
        },
        "members_listed": len(archive.names),
        "blocks_in_use": sum(
            1 for block in archive.block_table if block.flags & 0x80000000
        ),
        "validation_errors": archive.validate(),
    }
    emit(payload, as_json=args.json)
    return 0 if not payload["validation_errors"] else 1


def cmd_list(args: argparse.Namespace) -> int:
    archive = MPQArchive(args.archive)
    entries = []
    for name in archive.names:
        found = archive.lookup(name)
        if found is None:
            raise MPQError(f"{args.archive}: member failed lookup: {name!r}")
        slot, hash_entry = found
        block = archive.block_table[hash_entry.block_table_index]
        entries.append(
            {
                "name": name,
                "hash_slot": slot,
                "block_index": hash_entry.block_table_index,
                "offset": block.offset,
                "archived_size": block.archived_size,
                "size": block.size,
                "flags": block.flags,
            }
        )
    payload = {"archive": str(args.archive), "members": entries}
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        for entry in entries:
            print(
                f"{entry['name']}\tsize={entry['size']} "
                f"archived={entry['archived_size']} "
                f"flags=0x{entry['flags']:08X} hash_slot={entry['hash_slot']}"
            )
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    archive = MPQArchive(args.archive)
    errors = archive.validate()
    expected = [normalize_name(name) for name in args.expect_member or []]
    missing = [name for name in expected if archive.lookup(name) is None]
    by_lower = {name.lower(): name for name in archive.names}
    expected_differences = [
        name
        for name in expected
        if name not in missing and by_lower.get(name.lower()) != name
    ]
    for name in missing:
        errors.append(f"expected member is missing: {name}")
    for name in expected_differences:
        errors.append(f"expected member is not in (listfile): {name}")
    payload = {
        "archive": str(args.archive),
        "valid": not errors,
        "member_count": len(archive.names),
        "expected_members": expected,
        "errors": errors,
    }
    emit(payload, as_json=args.json)
    return 0 if not errors else 1


def cmd_extract(args: argparse.Namespace) -> int:
    archive = MPQArchive(args.archive)
    data = archive.read_file(args.member)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(data)
    emit(
        {
            "archive": str(args.archive),
            "member": normalize_name(args.member),
            "output": str(output),
            "size": len(data),
        },
        as_json=args.json,
    )
    return 0


def _report_payload(report: UpdateReport) -> dict[str, Any]:
    return {
        "source": str(report.source),
        "output": str(report.output),
        "added": list(report.added),
        "replaced": list(report.replaced),
        "preserved_count": len(report.preserved),
        "block_count": report.block_count,
    }


def cmd_update(args: argparse.Namespace) -> int:
    replacements: dict[str, bytes] = {}
    additions: dict[str, bytes] = {}
    for spec in args.replace or []:
        member, path = parse_member_file(spec, "--replace")
        if member in replacements:
            raise ValueError(f"duplicate --replace member: {member}")
        replacements[member] = path.read_bytes()
    for spec in args.add or []:
        member, path = parse_member_file(spec, "--add")
        if member in additions:
            raise ValueError(f"duplicate --add member: {member}")
        additions[member] = path.read_bytes()
    if not replacements and not additions:
        raise ValueError("update requires at least one --replace or --add")
    report = update_archive(args.source, args.output, replacements, additions)
    payload = _report_payload(report)
    payload["validation_errors"] = MPQArchive(args.output).validate()
    emit(payload, as_json=args.json)
    return 0 if not payload["validation_errors"] else 1


def cmd_compare(args: argparse.Namespace) -> int:
    left = MPQArchive(args.left)
    right = MPQArchive(args.right)
    left_by_lower = {name.lower(): name for name in left.names}
    right_by_lower = {name.lower(): name for name in right.names}
    if args.member:
        requested = [normalize_name(name) for name in args.member]
    else:
        requested = sorted(
            {*left_by_lower.values(), *right_by_lower.values()}, key=str.lower
        )
    added: list[str] = []
    removed: list[str] = []
    changed: list[str] = []
    missing_left: list[str] = []
    missing_right: list[str] = []
    same: list[str] = []
    for name in requested:
        lname = left_by_lower.get(name.lower())
        rname = right_by_lower.get(name.lower())
        if lname is None:
            missing_left.append(name)
        if rname is None:
            missing_right.append(name)
        if lname is None and rname is not None:
            added.append(rname)
        elif lname is not None and rname is None:
            removed.append(lname)
        elif lname is not None and rname is not None:
            if left.read_file(lname) == right.read_file(rname):
                same.append(rname)
            else:
                changed.append(rname)
    identical_bytes = Path(args.left).read_bytes() == Path(args.right).read_bytes()
    differences = bool(
        added
        or removed
        or changed
        or missing_left
        or missing_right
        or (args.byte_identical and not identical_bytes)
    )
    payload = {
        "left": str(args.left),
        "right": str(args.right),
        "checked_members": len(requested),
        "identical_members": len(same),
        "added_in_right": added,
        "removed_from_left": removed,
        "changed_members": changed,
        "requested_missing_in_left": missing_left,
        "requested_missing_in_right": missing_right,
        "byte_identical": identical_bytes,
        "identical": not differences,
    }
    emit(payload, as_json=args.json)
    if args.fail_on_diff and differences:
        return 1
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    info = sub.add_parser("info", help="show header, member and validation summary")
    info.add_argument("archive")
    info.add_argument("--json", action="store_true")
    info.set_defaults(func=cmd_info)

    listing = sub.add_parser("list", help="list members with client hash lookups")
    listing.add_argument("archive")
    listing.add_argument("--json", action="store_true")
    listing.set_defaults(func=cmd_list)

    validate = sub.add_parser(
        "validate", help="validate hash lookup, structure and all member reads"
    )
    validate.add_argument("archive")
    validate.add_argument(
        "--expect-member",
        action="append",
        metavar="MEMBER",
        help="require this member to exist and resolve (repeatable)",
    )
    validate.add_argument("--json", action="store_true")
    validate.set_defaults(func=cmd_validate)

    extract = sub.add_parser("extract", help="extract one member to a local file")
    extract.add_argument("archive")
    extract.add_argument("member")
    extract.add_argument("--output", required=True)
    extract.add_argument("--json", action="store_true")
    extract.set_defaults(func=cmd_extract)

    update = sub.add_parser(
        "update",
        help="add/replace members, preserving unchanged raw blocks and hash slots",
    )
    update.add_argument("source")
    update.add_argument("output")
    update.add_argument(
        "--replace",
        action="append",
        metavar="MEMBER=PATH",
        help="replace an existing archive member with a local file",
    )
    update.add_argument(
        "--add",
        action="append",
        metavar="MEMBER=PATH",
        help="add a new archive member from a local file",
    )
    update.add_argument("--json", action="store_true")
    update.set_defaults(func=cmd_update)

    compare = sub.add_parser(
        "compare", help="compare member contents (and optionally archive bytes)"
    )
    compare.add_argument("left")
    compare.add_argument("right")
    compare.add_argument(
        "--member",
        action="append",
        metavar="MEMBER",
        help="compare only this member (repeatable; default: all members)",
    )
    compare.add_argument(
        "--byte-identical",
        action="store_true",
        help="also require the two archive files to be byte-identical",
    )
    compare.add_argument(
        "--fail-on-diff",
        action="store_true",
        help="return exit code 1 when any difference is found",
    )
    compare.add_argument("--json", action="store_true")
    compare.set_defaults(func=cmd_compare)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (MPQError, OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
