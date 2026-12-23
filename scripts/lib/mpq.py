#!/usr/bin/env python3
"""Minimal pure-Python reader/writer for WoW 3.3.5a MPQ archives.

The project ships client patch archives and needs to edit them without losing
existing custom content.  This module deliberately preserves unchanged raw
file blocks byte-for-byte and rebuilds only the archive tables.

Important MPQ rules implemented here:
- Hash table probing starts at ``hash_string(name, TABLE_OFFSET) % size`` and
  uses linear probing.  ``HASH_A``/``HASH_B`` are stored/comparison fields,
  not the initial slot.
- Uncompressed files are stored directly; compressed single-unit files carry
  one compression byte; compressed multi-sector files carry a sector offset
  table followed by independently compressed sectors.
- Compressed file blocks must not be rebuilt unnecessarily when an archive is
  updated.
"""

from __future__ import annotations

import bz2
import struct
import zlib
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Mapping, Sequence

MPQ_MAGIC = b"MPQ\x1a"
HEADER_SIZE = 44
SECTOR_SIZE_SHIFT = 3
SECTOR_SIZE = 512 << SECTOR_SIZE_SHIFT  # 4096 bytes

MPQ_FILE_IMPLODE = 0x00000100
MPQ_FILE_COMPRESS = 0x00000200
MPQ_FILE_ENCRYPTED = 0x00010000
MPQ_FILE_FIX_KEY = 0x00020000
MPQ_FILE_SINGLE_UNIT = 0x01000000
MPQ_FILE_DELETE_MARKER = 0x02000000
MPQ_FILE_SECTOR_CRC = 0x04000000
MPQ_FILE_EXISTS = 0x80000000

EMPTY_HASH = (0xFFFFFFFF, 0xFFFFFFFF, 0xFFFF, 0xFFFF, 0xFFFFFFFF)

HASH_TABLE_OFFSET = 0
HASH_A = 1
HASH_B = 2
HASH_TABLE = 3

_HASH_TYPES = {
    "TABLE_OFFSET": HASH_TABLE_OFFSET,
    "HASH_A": HASH_A,
    "HASH_B": HASH_B,
    "TABLE": HASH_TABLE,
}


class MPQError(RuntimeError):
    pass


@dataclass(frozen=True)
class MPQHeader:
    header_size: int
    archive_size: int
    format_version: int
    sector_size_shift: int
    hash_table_offset: int
    block_table_offset: int
    hash_table_entries: int
    block_table_entries: int
    extended_block_table_offset: int = 0
    hash_table_offset_high: int = 0
    block_table_offset_high: int = 0


@dataclass(frozen=True)
class MPQHashEntry:
    hash_a: int
    hash_b: int
    locale: int
    platform: int
    block_table_index: int

    @property
    def is_empty(self) -> bool:
        return self.block_table_index == 0xFFFFFFFF


@dataclass(frozen=True)
class MPQBlockEntry:
    offset: int
    archived_size: int
    size: int
    flags: int


def _build_crypt_table() -> tuple[int, ...]:
    seed = 0x00100001
    table = [0] * 0x500
    for i in range(256):
        index = i
        for _ in range(5):
            seed = (seed * 125 + 3) % 0x2AAAAB
            temp1 = (seed & 0xFFFF) << 0x10
            seed = (seed * 125 + 3) % 0x2AAAAB
            temp2 = seed & 0xFFFF
            table[index] = (temp1 | temp2) & 0xFFFFFFFF
            index += 0x100
    return tuple(table)


_CRYPT_TABLE = _build_crypt_table()


def _hash_type(hash_type: int | str) -> int:
    if isinstance(hash_type, str):
        try:
            return _HASH_TYPES[hash_type]
        except KeyError as exc:
            raise ValueError(f"unknown MPQ hash type: {hash_type!r}") from exc
    if hash_type not in (0, 1, 2, 3):
        raise ValueError(f"invalid MPQ hash type: {hash_type!r}")
    return hash_type


def normalize_name(name: str | bytes) -> str:
    if isinstance(name, bytes):
        name = name.decode("utf-8")
    return name.replace("/", "\\")


def mpq_hash(name: str | bytes, hash_type: int | str) -> int:
    """Return the MPQ hash value for *name* using the requested hash type."""

    name = normalize_name(name)
    htype = _hash_type(hash_type)
    seed1 = 0x7FED7FED
    seed2 = 0xEEEEEEEE
    for ch in name.upper():
        code = ord(ch)
        if code > 0xFF:
            code = 0x3F
        value = _CRYPT_TABLE[(htype << 8) + code]
        seed1 = (value ^ ((seed1 + seed2) & 0xFFFFFFFF)) & 0xFFFFFFFF
        seed2 = (code + seed1 + seed2 + (seed2 << 5) + 3) & 0xFFFFFFFF
    return seed1


def decrypt_table(data: bytes, key: int) -> bytes:
    seed1 = key & 0xFFFFFFFF
    seed2 = 0xEEEEEEEE
    out = bytearray()
    for pos in range(0, len(data), 4):
        if pos + 4 > len(data):
            raise MPQError("encrypted MPQ table length is not a multiple of 4")
        encrypted = struct.unpack_from("<I", data, pos)[0]
        seed2 = (seed2 + _CRYPT_TABLE[0x400 + (seed1 & 0xFF)]) & 0xFFFFFFFF
        plain = (encrypted ^ ((seed1 + seed2) & 0xFFFFFFFF)) & 0xFFFFFFFF
        seed1 = ((((~seed1) << 0x15) + 0x11111111) | (seed1 >> 0x0B)) & 0xFFFFFFFF
        seed2 = (plain + seed2 + (seed2 << 5) + 3) & 0xFFFFFFFF
        out += struct.pack("<I", plain)
    return bytes(out)


def encrypt_table(data: bytes, key: int) -> bytes:
    seed1 = key & 0xFFFFFFFF
    seed2 = 0xEEEEEEEE
    out = bytearray()
    for pos in range(0, len(data), 4):
        if pos + 4 > len(data):
            raise MPQError("MPQ table length is not a multiple of 4")
        plain = struct.unpack_from("<I", data, pos)[0]
        seed2 = (seed2 + _CRYPT_TABLE[0x400 + (seed1 & 0xFF)]) & 0xFFFFFFFF
        encrypted = (plain ^ ((seed1 + seed2) & 0xFFFFFFFF)) & 0xFFFFFFFF
        seed1 = ((((~seed1) << 0x15) + 0x11111111) | (seed1 >> 0x0B)) & 0xFFFFFFFF
        seed2 = (plain + seed2 + (seed2 << 5) + 3) & 0xFFFFFFFF
        out += struct.pack("<I", encrypted)
    return bytes(out)


def _hash_table_key() -> int:
    return mpq_hash("(hash table)", HASH_TABLE)


def _block_table_key() -> int:
    return mpq_hash("(block table)", HASH_TABLE)


def _decompress_stream(blob: bytes) -> bytes:
    if not blob:
        raise MPQError("empty compressed MPQ stream")
    compression_type = blob[0]
    payload = blob[1:]
    if compression_type == 0:
        return payload
    if compression_type == 2:
        try:
            return zlib.decompress(payload, 15)
        except zlib.error as exc:
            raise MPQError(f"invalid zlib MPQ sector: {exc}") from exc
    if compression_type == 16:
        try:
            return bz2.decompress(payload)
        except OSError as exc:
            raise MPQError(f"invalid bzip2 MPQ sector: {exc}") from exc
    raise MPQError(f"unsupported MPQ compression type: {compression_type}")


def _encode_multi_sector_compressed(data: bytes) -> bytes:
    sectors = max(1, (len(data) + SECTOR_SIZE - 1) // SECTOR_SIZE)
    table_size = 4 * (sectors + 1)
    positions = [table_size]
    blobs: list[bytes] = []
    for index in range(sectors):
        raw = data[index * SECTOR_SIZE : (index + 1) * SECTOR_SIZE]
        compressed = b"\x02" + zlib.compress(raw, 9) if raw else b""
        blob = compressed if raw and len(compressed) < len(raw) else raw
        blobs.append(blob)
        positions.append(positions[-1] + len(blob))
    return struct.pack(f"<{len(positions)}I", *positions) + b"".join(blobs)


def _encode_single_unit(data: bytes) -> bytes:
    compressed = b"\x02" + zlib.compress(data, 9)
    return compressed if len(compressed) < len(data) else data


@dataclass(frozen=True)
class UpdateReport:
    source: Path
    output: Path
    added: tuple[str, ...]
    replaced: tuple[str, ...]
    preserved: tuple[str, ...]
    block_count: int


class MPQArchive:
    """Read-only MPQ archive with client-semantics hash lookup."""

    def __init__(self, path: str | Path, *, load_listfile: bool = True):
        self.path = Path(path)
        self.raw = self.path.read_bytes()
        self.header = self._read_header()
        self.hash_table = self._read_hash_table()
        self.block_table = self._read_block_table()
        self.names: list[str] = []
        if load_listfile:
            self.names = self._read_listfile()

    def _read_header(self) -> MPQHeader:
        if len(self.raw) < 32:
            raise MPQError(f"{self.path}: file is too small for MPQ header")
        magic, header_size, archive_size, fmt, shift, ht_pos, bt_pos, ht_entries, bt_entries = (
            struct.unpack_from("<4sIIHHIIII", self.raw, 0)
        )
        if magic != MPQ_MAGIC:
            raise MPQError(f"{self.path}: unsupported magic {magic!r}")
        if header_size not in (32, HEADER_SIZE):
            raise MPQError(f"{self.path}: unsupported MPQ header size {header_size}")
        if fmt != 1 or header_size != HEADER_SIZE:
            raise MPQError(
                f"{self.path}: unsupported MPQ format/header version {fmt}/{header_size}"
            )
        if archive_size != len(self.raw):
            raise MPQError(
                f"{self.path}: header archive_size={archive_size}, actual={len(self.raw)}"
            )
        ext_offset, ht_high, bt_high = struct.unpack_from("<q2h", self.raw, 32)
        if ext_offset != 0 or ht_high != 0 or bt_high != 0:
            raise MPQError(f"{self.path}: large/extended MPQ offsets are unsupported")
        if shift < 1 or shift > 8:
            raise MPQError(f"{self.path}: invalid sector size shift {shift}")
        if ht_entries == 0 or ht_entries & (ht_entries - 1):
            raise MPQError(f"{self.path}: hash table size must be a power of two")
        if ht_pos + ht_entries * 16 > len(self.raw):
            raise MPQError(f"{self.path}: hash table outside archive")
        if bt_pos + bt_entries * 16 > len(self.raw):
            raise MPQError(f"{self.path}: block table outside archive")
        return MPQHeader(
            header_size=header_size,
            archive_size=archive_size,
            format_version=fmt,
            sector_size_shift=shift,
            hash_table_offset=ht_pos,
            block_table_offset=bt_pos,
            hash_table_entries=ht_entries,
            block_table_entries=bt_entries,
            extended_block_table_offset=ext_offset,
            hash_table_offset_high=ht_high,
            block_table_offset_high=bt_high,
        )

    def _read_hash_table(self) -> list[MPQHashEntry]:
        raw = self.raw[
            self.header.hash_table_offset : self.header.hash_table_offset
            + self.header.hash_table_entries * 16
        ]
        plain = decrypt_table(raw, _hash_table_key())
        return [MPQHashEntry(*struct.unpack_from("<2I2HI", plain, pos * 16))
                for pos in range(self.header.hash_table_entries)]

    def _read_block_table(self) -> list[MPQBlockEntry]:
        raw = self.raw[
            self.header.block_table_offset : self.header.block_table_offset
            + self.header.block_table_entries * 16
        ]
        plain = decrypt_table(raw, _block_table_key())
        return [MPQBlockEntry(*struct.unpack_from("<4I", plain, pos * 16))
                for pos in range(self.header.block_table_entries)]

    def _read_listfile(self) -> list[str]:
        data = self.read_file("(listfile)")
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise MPQError(f"{self.path}: invalid UTF-8 in (listfile): {exc}") from exc
        names = [normalize_name(line) for line in text.splitlines() if line.strip()]
        if len(names) != len(set(names)):
            raise MPQError(f"{self.path}: duplicate names in (listfile)")
        return names

    def lookup(self, name: str | bytes) -> tuple[int, MPQHashEntry] | None:
        """Look up *name* exactly as the client does (TABLE_OFFSET probing)."""

        name = normalize_name(name)
        size = self.header.hash_table_entries
        start = mpq_hash(name, HASH_TABLE_OFFSET) % size
        hash_a = mpq_hash(name, HASH_A)
        hash_b = mpq_hash(name, HASH_B)
        for offset in range(size):
            slot = (start + offset) % size
            entry = self.hash_table[slot]
            if entry.is_empty:
                return None
            if entry.hash_a == hash_a and entry.hash_b == hash_b:
                return slot, entry
        return None

    def block_for(self, name: str | bytes) -> MPQBlockEntry:
        found = self.lookup(name)
        if found is None:
            raise MPQError(f"{self.path}: member not found by hash lookup: {name!r}")
        _, entry = found
        if entry.block_table_index >= len(self.block_table):
            raise MPQError(f"{self.path}: invalid block index for {name!r}")
        return self.block_table[entry.block_table_index]

    def read_file(self, name: str | bytes) -> bytes:
        name = normalize_name(name)
        block = self.block_for(name)
        if not block.flags & MPQ_FILE_EXISTS:
            raise MPQError(f"{self.path}: block does not have EXISTS flag: {name}")
        if block.archived_size == 0:
            return b""
        if block.flags & MPQ_FILE_ENCRYPTED:
            raise MPQError(f"{self.path}: encrypted member unsupported: {name}")
        if block.offset + block.archived_size > len(self.raw):
            raise MPQError(f"{self.path}: block outside archive: {name}")
        payload = self.raw[block.offset : block.offset + block.archived_size]
        if not (block.flags & MPQ_FILE_COMPRESS):
            if len(payload) != block.size:
                raise MPQError(
                    f"{self.path}: uncompressed member {name!r} size mismatch "
                    f"({len(payload)} vs {block.size})"
                )
            return payload
        if block.flags & MPQ_FILE_SINGLE_UNIT:
            if block.archived_size < block.size:
                result = _decompress_stream(payload)
            else:
                result = payload
            if len(result) != block.size:
                raise MPQError(
                    f"{self.path}: single-unit member {name!r} decompressed to "
                    f"{len(result)}, expected {block.size}"
                )
            return result
        if block.archived_size < 4:
            raise MPQError(f"{self.path}: truncated sector table for {name!r}")
        sector_size = 512 << self.header.sector_size_shift
        sectors = max(1, (block.size + sector_size - 1) // sector_size)
        table_size = 4 * (sectors + 1)
        if block.archived_size < table_size:
            raise MPQError(f"{self.path}: truncated sector table for {name!r}")
        positions = struct.unpack_from(f"<{sectors + 1}I", payload, 0)
        if positions[0] != table_size:
            raise MPQError(
                f"{self.path}: bad sector table start for {name!r}: "
                f"{positions[0]} != {table_size}"
            )
        if any(b < a for a, b in zip(positions, positions[1:])):
            raise MPQError(f"{self.path}: non-monotonic sector table for {name!r}")
        if positions[-1] != block.archived_size:
            raise MPQError(
                f"{self.path}: sector table end {positions[-1]} != "
                f"archived_size {block.archived_size} for {name!r}"
            )
        out = bytearray()
        remaining = block.size
        for index in range(sectors):
            start, end = positions[index], positions[index + 1]
            sector = payload[start:end]
            expected = min(sector_size, remaining)
            if len(sector) == expected:
                chunk = sector
            elif len(sector) < expected:
                chunk = _decompress_stream(sector)
            else:
                raise MPQError(
                    f"{self.path}: invalid sector size for {name!r} sector {index}"
                )
            if len(chunk) != expected:
                raise MPQError(
                    f"{self.path}: sector {index} of {name!r} decompressed to "
                    f"{len(chunk)}, expected {expected}"
                )
            out += chunk
            remaining -= expected
        return bytes(out)

    def validate(self) -> list[str]:
        """Validate structure, client hash lookup and all listed members.

        Every member in ``(listfile)`` plus ``(listfile)`` itself must resolve
        through the client's ``TABLE_OFFSET`` linear-probe lookup.  Orphaned
        hash entries or block-table entries indicate a corrupt/rewritten table
        even when the file happens to decompress.
        """

        errors: list[str] = []
        if len(self.block_table) != self.header.block_table_entries:
            errors.append("block table entry count mismatch")
        if len(self.hash_table) != self.header.hash_table_entries:
            errors.append("hash table entry count mismatch")

        lookup_names = list(self.names)
        if "(listfile)" not in lookup_names:
            lookup_names.append("(listfile)")
        listed_blocks: dict[int, str] = {}
        reached_slots: set[int] = set()
        for name in lookup_names:
            found = self.lookup(name)
            if found is None:
                errors.append(f"client hash lookup failed for {name!r}")
                continue
            slot, entry = found
            reached_slots.add(slot)
            if entry.block_table_index >= len(self.block_table):
                errors.append(f"{name!r}: invalid block index {entry.block_table_index}")
                continue
            previous = listed_blocks.get(entry.block_table_index)
            if previous is not None:
                errors.append(
                    f"block {entry.block_table_index} is shared by {previous!r} and {name!r}"
                )
            listed_blocks[entry.block_table_index] = name
            try:
                self.read_file(name)
            except MPQError as exc:
                errors.append(str(exc))

        for slot, entry in enumerate(self.hash_table):
            if entry.is_empty:
                continue
            if entry.block_table_index >= len(self.block_table):
                errors.append(
                    f"hash entry {slot} references missing block {entry.block_table_index}"
                )
            if slot not in reached_slots:
                errors.append(
                    f"hash entry {slot} is not reachable by any listed name"
                )

        for index, block in enumerate(self.block_table):
            if not block.flags & MPQ_FILE_EXISTS:
                continue
            if index not in listed_blocks:
                errors.append(
                    f"block {index} is not referenced by any resolved member"
                )
        return errors


def _build_hash_entries(
    items: Iterable[tuple[str, int]],
    size: int,
    preserved: Mapping[str, tuple[int, int, int, int, int]] | None = None,
) -> list[MPQHashEntry]:
    """Build a client-compatible hash table using ``TABLE_OFFSET`` probing.

    ``preserved`` maps normalized names to ``(slot, locale, platform, hash_a,
    hash_b)`` from an archive with the same hash table size.  Keeping existing
    entries at their original slots guarantees unaffected members keep their
    hash placement when an archive is updated; new names are inserted by
    standard linear probing.
    """

    item_list = [(normalize_name(name), block_index) for name, block_index in items]
    entries = [MPQHashEntry(*EMPTY_HASH) for _ in range(size)]
    placed: set[str] = set()
    if preserved:
        for name, block_index in item_list:
            old = preserved.get(name)
            if old is None:
                continue
            slot, locale, platform, old_hash_a, old_hash_b = old
            hash_a = mpq_hash(name, HASH_A)
            hash_b = mpq_hash(name, HASH_B)
            if (
                slot >= size
                or not entries[slot].is_empty
                or old_hash_a != hash_a
                or old_hash_b != hash_b
            ):
                continue
            entries[slot] = MPQHashEntry(
                hash_a, hash_b, locale, platform, block_index
            )
            placed.add(name)
    for name, block_index in item_list:
        if name in placed:
            continue
        start = mpq_hash(name, HASH_TABLE_OFFSET) % size
        slot = start
        while not entries[slot].is_empty:
            slot = (slot + 1) % size
            if slot == start:
                raise MPQError("MPQ hash table is full")
        entries[slot] = MPQHashEntry(
            mpq_hash(name, HASH_A),
            mpq_hash(name, HASH_B),
            0,
            0,
            block_index,
        )
    return entries


def _write_mpq(
    output: Path,
    blocks: Sequence[tuple[str, bytes, int, int]],
    *,
    hash_table_size: int | None = None,
    preserved_hash_entries: Mapping[str, tuple[int, int, int, int, int]] | None = None,
) -> None:
    """Write an MPQ from (name, stored_bytes, size, flags) blocks.

    The trailing ``(listfile)`` block is supplied by the caller.
    """

    block_entries: list[MPQBlockEntry] = []
    file_parts: list[bytes] = []
    offset = HEADER_SIZE
    for _name, stored, size, flags in blocks:
        block_entries.append(MPQBlockEntry(offset, len(stored), size, flags))
        file_parts.append(stored)
        offset += len(stored)
    if hash_table_size is None:
        hash_table_size = 32
        while hash_table_size < len(blocks) * 2:
            hash_table_size *= 2
    if hash_table_size & (hash_table_size - 1):
        raise MPQError("hash_table_size must be a power of two")
    if hash_table_size < len(blocks):
        raise MPQError("hash table is too small for all blocks")
    hash_entries = _build_hash_entries(
        ((name, index) for index, (name, _stored, _size, _flags) in enumerate(blocks)),
        hash_table_size,
        preserved=preserved_hash_entries,
    )
    hash_raw = b"".join(
        struct.pack(
            "<2I2HI",
            entry.hash_a,
            entry.hash_b,
            entry.locale,
            entry.platform,
            entry.block_table_index,
        )
        for entry in hash_entries
    )
    hash_encrypted = encrypt_table(hash_raw, _hash_table_key())
    block_raw = b"".join(
        struct.pack("<4I", entry.offset, entry.archived_size, entry.size, entry.flags)
        for entry in block_entries
    )
    block_encrypted = encrypt_table(block_raw, _block_table_key())
    hash_table_offset = offset
    block_table_offset = hash_table_offset + len(hash_encrypted)
    archive_size = block_table_offset + len(block_encrypted)
    header = struct.pack(
        "<4sIIHHIIII",
        MPQ_MAGIC,
        HEADER_SIZE,
        archive_size,
        1,
        SECTOR_SIZE_SHIFT,
        hash_table_offset,
        block_table_offset,
        hash_table_size,
        len(block_entries),
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("wb") as stream:
        stream.write(header)
        stream.write(b"\x00" * 12)
        for part in file_parts:
            stream.write(part)
        stream.write(hash_encrypted)
        stream.write(block_encrypted)


def create_archive(path: str | Path, files: Mapping[str, bytes]) -> None:
    """Create a small standards-compliant MPQ archive (mostly for tests/tools)."""

    normalized = {normalize_name(name): bytes(data) for name, data in files.items()}
    names = sorted(normalized, key=str.lower)
    blocks: list[tuple[str, bytes, int, int]] = []
    for name in names:
        data = normalized[name]
        stored = _encode_multi_sector_compressed(data)
        blocks.append(
            (name, stored, len(data), MPQ_FILE_EXISTS | MPQ_FILE_COMPRESS)
        )
    listfile_data = ("\r\n".join(names) + "\r\n").encode("utf-8")
    listfile_stored = _encode_single_unit(listfile_data)
    blocks.append(
        (
            "(listfile)",
            listfile_stored,
            len(listfile_data),
            MPQ_FILE_EXISTS | MPQ_FILE_SINGLE_UNIT | MPQ_FILE_COMPRESS,
        )
    )
    size = 32
    while size < len(blocks) * 2:
        size *= 2
    _write_mpq(Path(path), blocks, hash_table_size=size)


def update_archive(
    source: str | Path,
    output: str | Path,
    replacements: Mapping[str, bytes] | None = None,
    additions: Mapping[str, bytes] | None = None,
) -> UpdateReport:
    """Update an MPQ while preserving raw blocks of unchanged members."""

    source = Path(source)
    output = Path(output)
    replacements = {normalize_name(k): bytes(v) for k, v in (replacements or {}).items()}
    additions = {normalize_name(k): bytes(v) for k, v in (additions or {}).items()}
    archive = MPQArchive(source)
    existing = set(archive.names)
    missing = sorted(set(replacements) - existing)
    if missing:
        raise MPQError(f"replacement member(s) not found in {source}: {missing}")
    duplicates = sorted(set(additions) & existing)
    if duplicates:
        raise MPQError(f"addition member(s) already exist in {source}: {duplicates}")

    names = list(archive.names)
    for name in additions:
        if name in names:
            continue
        pos = len(names)
        for index, old in enumerate(names):
            if old.lower() > name.lower():
                pos = index
                break
        names.insert(pos, name)

    blocks: list[tuple[str, bytes, int, int]] = []
    for name in names:
        if name in replacements or name in additions:
            data = replacements.get(name, additions.get(name, b""))
            stored = _encode_multi_sector_compressed(data)
            blocks.append(
                (
                    name,
                    stored,
                    len(data),
                    MPQ_FILE_EXISTS | MPQ_FILE_COMPRESS,
                )
            )
        else:
            block = archive.block_for(name)
            stored = archive.raw[block.offset : block.offset + block.archived_size]
            blocks.append((name, stored, block.size, block.flags))
    listfile_data = ("\r\n".join(names) + "\r\n").encode("utf-8")
    listfile_stored = _encode_single_unit(listfile_data)
    blocks.append(
        (
            "(listfile)",
            listfile_stored,
            len(listfile_data),
            MPQ_FILE_EXISTS | MPQ_FILE_SINGLE_UNIT | MPQ_FILE_COMPRESS,
        )
    )
    hash_size = archive.header.hash_table_entries
    while hash_size < len(blocks) * 2:
        hash_size *= 2
    preserved_entries: dict[str, tuple[int, int, int, int, int]] = {}
    if hash_size == archive.header.hash_table_entries:
        for name in [*archive.names, "(listfile)"]:
            found = archive.lookup(name)
            if found is None:
                continue
            slot, entry = found
            preserved_entries[normalize_name(name)] = (
                slot,
                entry.locale,
                entry.platform,
                entry.hash_a,
                entry.hash_b,
            )
    _write_mpq(
        output,
        blocks,
        hash_table_size=hash_size,
        preserved_hash_entries=preserved_entries or None,
    )

    updated = MPQArchive(output).validate()
    if updated:
        raise MPQError(f"updated archive failed validation: {updated[:3]}")
    check = MPQArchive(output)
    for name, data in {**replacements, **additions}.items():
        if check.read_file(name) != data:
            raise MPQError(f"updated member content mismatch: {name}")
    # Preserve unchanged members' raw blocks byte-for-byte.
    for name in archive.names:
        if name in replacements:
            continue
        old_block = archive.block_for(name)
        new_block = check.block_for(name)
        old_raw = archive.raw[old_block.offset : old_block.offset + old_block.archived_size]
        new_raw = check.raw[new_block.offset : new_block.offset + new_block.archived_size]
        if old_raw != new_raw or old_block.size != new_block.size or old_block.flags != new_block.flags:
            raise MPQError(f"unchanged member block was modified: {name}")
    return UpdateReport(
        source=source,
        output=output,
        added=tuple(sorted(additions)),
        replaced=tuple(sorted(replacements)),
        preserved=tuple(sorted(existing - set(replacements))),
        block_count=len(blocks),
    )
