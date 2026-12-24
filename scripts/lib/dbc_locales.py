#!/usr/bin/env python3
"""WoW 3.3.5a DBC localized-string layout helpers.

The 16 locale slots stored in a DBC ``langstringref`` block do **not** follow
the order of column names emitted in AzerothCore's ``*_dbc`` SQL tables.
For example, the client's ``esES`` slot is offset 6 in the DBC string block,
while the SQL column named ``*_Lang_esES`` is at offset 9.  Writing Spanish
only to the SQL-labelled offset leaves the real client slot empty (the player
then sees a trainer recipe row with no name/description).

Verified client DBC slots (3.3.5a):
    0 enUS/enGB, 1 koKR, 2 frFR, 3 deDE, 4 zhCN/enCN, 5 zhTW/enTW,
    6 esES, 7 esMX, 8 ruRU, 9 jaJP (unused/unknown), 10 ptPT/ptBR,
    11 itIT, 12-15 unused.

SQL overlay tables in this project expose a different label order:
    enUS, enGB, koKR, frFR, deDE, enCN, zhCN, enTW, zhTW,
    esES, esMX, ruRU, ptPT, ptBR, itIT, Unk

A localized block always occupies 16 string fields followed by one mask field.
"""

from __future__ import annotations

from struct import unpack_from
from typing import Iterable, Sequence

# Canonical client DBC locale slots (offset inside a langstringref).
DBC_LOCALE_SLOTS = {
    "enUS": 0,
    "enGB": 0,
    "koKR": 1,
    "frFR": 2,
    "deDE": 3,
    "zhCN": 4,
    "enCN": 4,
    "zhTW": 5,
    "enTW": 5,
    "esES": 6,
    "esMX": 7,
    "ruRU": 8,
    "jaJP": 9,
    "ptPT": 10,
    "ptBR": 10,
    "itIT": 11,
    "unknown12": 12,
    "unknown13": 13,
    "unknown14": 14,
    "unknown15": 15,
}

# Column offset of each SQL ``*_Lang_<locale>`` label in AzerothCore's table.
SQL_LOCALE_LABEL_SLOTS = {
    "enUS": 0,
    "enGB": 1,
    "koKR": 2,
    "frFR": 3,
    "deDE": 4,
    "enCN": 5,
    "zhCN": 6,
    "enTW": 7,
    "zhTW": 8,
    "esES": 9,
    "esMX": 10,
    "ruRU": 11,
    "ptPT": 12,
    "ptBR": 13,
    "itIT": 14,
    "Unk": 15,
}

# Verified localized-block starts in the client DBC files used by features.
SPELL_LOCALE_GROUPS = {
    "Name": 136,          # fields 136..151, mask 152
    "NameSubtext": 153,   # Rank
    "Description": 170,
    "AuraDescription": 187,
}
SPELL_ITEM_ENCHANTMENT_LOCALE_GROUPS = {
    "Name": 14,           # fields 14..29, mask 30
}
ITEM_LIMIT_CATEGORY_LOCALE_GROUPS = {
    "Name": 1,            # fields 1..16, mask 17
}

# Useful aliases for already verified positions.
SPELL_NAME_ENUS = SPELL_LOCALE_GROUPS["Name"] + DBC_LOCALE_SLOTS["enUS"]
SPELL_NAME_ESES = SPELL_LOCALE_GROUPS["Name"] + DBC_LOCALE_SLOTS["esES"]
SPELL_DESCRIPTION_ENUS = SPELL_LOCALE_GROUPS["Description"] + DBC_LOCALE_SLOTS["enUS"]
SPELL_DESCRIPTION_ESES = SPELL_LOCALE_GROUPS["Description"] + DBC_LOCALE_SLOTS["esES"]
SPELL_AURA_DESCRIPTION_ENUS = SPELL_LOCALE_GROUPS["AuraDescription"] + DBC_LOCALE_SLOTS["enUS"]
SPELL_AURA_DESCRIPTION_ESES = SPELL_LOCALE_GROUPS["AuraDescription"] + DBC_LOCALE_SLOTS["esES"]
ENCHANT_NAME_ENUS = SPELL_ITEM_ENCHANTMENT_LOCALE_GROUPS["Name"] + DBC_LOCALE_SLOTS["enUS"]
ENCHANT_NAME_ESES = SPELL_ITEM_ENCHANTMENT_LOCALE_GROUPS["Name"] + DBC_LOCALE_SLOTS["esES"]


def dbc_locale_slot(locale: str) -> int:
    """Return the client-DBC field offset for a locale label."""

    try:
        return DBC_LOCALE_SLOTS[locale]
    except KeyError as exc:
        raise ValueError(f"unknown DBC locale label: {locale!r}") from exc


def sql_locale_label_slot(locale: str) -> int:
    """Return the offset of a locale label inside AzerothCore's SQL schema."""

    try:
        return SQL_LOCALE_LABEL_SLOTS[locale]
    except KeyError as exc:
        raise ValueError(f"unknown SQL locale label: {locale!r}") from exc


def dbc_locale_field(group_start: int, locale: str) -> int:
    """Return the absolute raw field index for a localized DBC field."""

    return group_start + dbc_locale_slot(locale)


def sql_locale_field(group_start: int, locale: str) -> int:
    """Return the positional column index of a SQL ``*_Lang_*`` value."""

    return group_start + sql_locale_label_slot(locale)


def read_dbc_string(string_block: bytes, offset: int) -> str:
    """Decode a NUL-terminated string offset from a WDBC string block."""

    if not offset or offset >= len(string_block):
        return ""
    end = string_block.find(b"\x00", offset)
    if end < 0:
        end = len(string_block)
    return string_block[offset:end].decode("utf-8", errors="replace")


def get_localized_string(
    fields: Sequence[int],
    group_start: int,
    locale: str,
    string_block: bytes,
) -> str:
    """Read a localized string from a DBC field sequence."""

    idx = dbc_locale_field(group_start, locale)
    if idx >= len(fields):
        raise IndexError(f"field index {idx} outside record of {len(fields)} fields")
    return read_dbc_string(string_block, int(fields[idx]))


def find_nonempty_locales(
    fields: Sequence[int],
    group_start: int,
    string_block: bytes,
) -> dict[int, str]:
    """Return {DBC locale slot: text} for all non-empty slots in a block."""

    result: dict[int, str] = {}
    for slot in range(16):
        idx = group_start + slot
        if idx >= len(fields):
            break
        text = read_dbc_string(string_block, int(fields[idx]))
        if text:
            result[slot] = text
    return result


def localized_field_indexes(group_start: int) -> Iterable[int]:
    """Yield all 16 DBC locale field indexes for a localized block."""

    return range(group_start, group_start + 16)
