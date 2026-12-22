#!/usr/bin/env python3
"""Shared WDBC (WoW 3.3.5a DBC) reader/writer helpers.

The library deliberately works with raw 32-bit records. It preserves every
record byte and the complete string block; callers decide whether a specific
DBC has named fields or scalar overrides.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Mapping

HEADER_SIZE = 20
WDBC_MAGIC = b"WDBC"
MAX_ID = 0xFFFFFFFF


class DBCError(RuntimeError):
    pass


@dataclass(frozen=True)
class DBCHeader:
    record_count: int
    field_count: int
    record_size: int
    string_block_size: int


@dataclass(frozen=True)
class DBCFile:
    path: Path
    header: DBCHeader
    records: list[tuple[int, bytes]]
    string_block: bytes

    def unique_keys(self) -> set[int]:
        return {key for key, _ in self.records}

    def id_map(self, require_unique: bool = True) -> dict[int, bytes]:
        result: dict[int, bytes] = {}
        for key, raw in self.records:
            if key in result and require_unique:
                raise DBCError(f"{self.path}: duplicate first-field value: {key}")
            result[key] = raw
        return result

    def first_field_ids(self) -> set[int]:
        return self.unique_keys()


@dataclass(frozen=True)
class CloneResult:
    records: dict[int, bytes]
    added: list[int]
    replaced: list[int]
    skipped: list[int]


def read_dbc(
    path: Path,
    *,
    expected_fields: int | None = None,
    expected_record_size: int | None = None,
    require_unique_first_field: bool = False,
) -> DBCFile:
    data = Path(path).read_bytes()

    if len(data) < HEADER_SIZE:
        raise DBCError(f"{path}: file is too small to be a DBC")

    if data[:4] != WDBC_MAGIC:
        raise DBCError(
            f"{path}: unsupported magic {data[:4]!r}; expected {WDBC_MAGIC!r}"
        )

    header = DBCHeader(*struct.unpack_from("<4I", data, 4))

    # Some WDBC tables use byte-sized columns or mixed layouts, so field_count
    # is metadata rather than a guarantee of record_size == field_count * 4.
    if header.record_size < 1:
        raise DBCError(
            f"{path}: invalid record layout: fields={header.field_count}, "
            f"record_size={header.record_size}"
        )

    if expected_fields is not None and header.field_count != expected_fields:
        raise DBCError(
            f"{path}: unexpected field_count={header.field_count}; "
            f"expected {expected_fields}"
        )

    if (
        expected_record_size is not None
        and header.record_size != expected_record_size
    ):
        raise DBCError(
            f"{path}: unexpected record_size={header.record_size}; "
            f"expected {expected_record_size}"
        )

    expected_size = (
        HEADER_SIZE
        + header.record_count * header.record_size
        + header.string_block_size
    )
    if len(data) != expected_size:
        raise DBCError(
            f"{path}: size mismatch: header expects {expected_size} bytes, "
            f"file has {len(data)} bytes"
        )

    records: list[tuple[int, bytes]] = []
    seen: set[int] = set()
    pos = HEADER_SIZE
    for _ in range(header.record_count):
        raw = data[pos:pos + header.record_size]
        key = int.from_bytes(raw[:4].ljust(4, b"\0"), "little")
        if key in seen and require_unique_first_field:
            raise DBCError(f"{path}: duplicate first-field value: {key}")
        seen.add(key)
        records.append((key, raw))
        pos += header.record_size

    string_block = data[pos:pos + header.string_block_size]
    return DBCFile(Path(path), header, records, string_block)


def parse_id_spec(specs: Iterable[str]) -> set[int]:
    result: set[int] = set()
    for spec in specs:
        for token in spec.split(","):
            token = token.strip()
            if not token:
                continue
            if "-" in token:
                left, right = token.split("-", 1)
                start = int(left, 0)
                end = int(right, 0)
                if end < start:
                    raise ValueError(f"Invalid descending range: {token}")
                result.update(range(start, end + 1))
            else:
                result.add(int(token, 0))
    return result


def unpack_record(raw: bytes) -> tuple[int, ...]:
    if len(raw) % 4 != 0:
        raise DBCError("record size is not a multiple of four bytes")
    return struct.unpack(f"<{len(raw) // 4}I", raw)


def field_diff_indices(raw_a: bytes, raw_b: bytes) -> list[int]:
    if len(raw_a) != len(raw_b):
        raise DBCError(
            f"Cannot diff records of different sizes: {len(raw_a)} vs {len(raw_b)}"
        )
    if len(raw_a) % 4 != 0 or len(raw_b) % 4 != 0:
        return []
    fields_a = unpack_record(raw_a)
    fields_b = unpack_record(raw_b)
    return [
        index
        for index, (value_a, value_b) in enumerate(zip(fields_a, fields_b))
        if value_a != value_b
    ]


def write_dbc(
    path: Path,
    header: DBCHeader,
    records: Mapping[int, bytes] | Iterable[tuple[int, bytes]],
    string_block: bytes,
) -> DBCFile:
    record_map = dict(records)
    for key, raw in record_map.items():
        if key < 0 or key > MAX_ID:
            raise DBCError(f"Invalid record key: {key}")
        if len(raw) != header.record_size:
            raise DBCError(
                f"Record {key}: size {len(raw)} does not match header "
                f"record_size {header.record_size}"
            )

    ordered = sorted(record_map.items())
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("wb") as stream:
        stream.write(WDBC_MAGIC)
        stream.write(
            struct.pack(
                "<4I",
                len(ordered),
                header.field_count,
                header.record_size,
                len(string_block),
            )
        )
        for _, raw in ordered:
            stream.write(raw)
        stream.write(string_block)

    written = read_dbc(output, require_unique_first_field=True)
    if written.header.record_count != len(ordered):
        raise DBCError("Post-write validation failed: record count")
    if written.string_block != string_block:
        raise DBCError("Post-write validation failed: string block changed")
    written_ids = [key for key, _ in written.records]
    if written_ids != sorted(key for key, _ in ordered):
        raise DBCError("Post-write validation failed: records are not sorted")
    return written


def clone_records(
    source: DBCFile,
    ids_to_clone: Mapping[int, int],
    *,
    replace_existing: bool = False,
) -> CloneResult:
    records = source.id_map(require_unique=True)
    missing_sources = sorted(
        {clone_id for clone_id in ids_to_clone.values() if clone_id not in records}
    )
    if missing_sources:
        raise DBCError(
            "Clone source ID(s) not present in DBC: "
            + ", ".join(map(str, missing_sources))
        )

    added: list[int] = []
    replaced: list[int] = []
    skipped: list[int] = []
    for record_id, clone_id in sorted(ids_to_clone.items()):
        if record_id <= 0 or record_id > MAX_ID:
            raise DBCError(f"Invalid record ID: {record_id}")
        if source.header.record_size < 4:
            raise DBCError(
                "Cannot clone by first-field ID: records are smaller than four bytes"
            )
        if record_id in records and not replace_existing:
            skipped.append(record_id)
            continue
        new_raw = struct.pack("<I", record_id) + records[clone_id][4:]
        if record_id in records:
            replaced.append(record_id)
        else:
            added.append(record_id)
        records[record_id] = new_raw

    return CloneResult(records, added, replaced, skipped)
