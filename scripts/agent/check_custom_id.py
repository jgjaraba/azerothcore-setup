#!/usr/bin/env python3
"""Check whether a project custom ID is occupied or suggest a free block.

Examples:
    python3 scripts/agent/check_custom_id.py check --domain item_template --id 90050
    python3 scripts/agent/check_custom_id.py check --domain spell_dbc --range 90100-90199
    python3 scripts/agent/check_custom_id.py check --domain item_template --id 90050 --dev
    python3 scripts/agent/check_custom_id.py suggest --domain quest_template --size 100

The checker is evidence-based: "no evidence found" is not a global reservation
and finding no evidence inside a historical gap does not authorize filling it;
allocate a recorded block suggested by ADR-0008 instead.
See docs/project/decisions/ADR-0008-custom-id-allocation-policy.md.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT_DEFAULT = SCRIPT_DIR.parents[1]
sys.path.insert(0, str(SCRIPT_DIR.parent))

from lib.wdbc import DBCError, MAX_ID, read_dbc  # noqa: E402

DEFAULT_START = 90000


@dataclass(frozen=True)
class Domain:
    name: str
    label: str
    dbc_files: tuple[str, ...] = ()
    db_table: tuple[str, str] | None = None
    sql_scan: bool = True


DOMAINS: dict[str, Domain] = {
    "item_template": Domain(
        "item_template",
        "item_template / Item.dbc",
        ("Item.dbc",),
        ("item_template", "entry"),
    ),
    "spell_dbc": Domain(
        "spell_dbc",
        "spell_dbc / Spell.dbc",
        ("Spell.dbc",),
        ("spell_dbc", "ID"),
    ),
    "quest_template": Domain(
        "quest_template",
        "quest_template",
        db_table=("quest_template", "ID"),
    ),
    "creature_template": Domain(
        "creature_template",
        "creature_template",
        db_table=("creature_template", "entry"),
    ),
    "creature_guid": Domain(
        "creature_guid",
        "creature.guid spawn GUIDs",
        db_table=("creature", "guid"),
    ),
    "creature_display": Domain(
        "creature_display",
        "CreatureDisplayInfo*.dbc / creature displays",
        ("CreatureDisplayInfo.dbc", "CreatureDisplayInfoExtra.dbc"),
    ),
    "gossip": Domain(
        "gossip",
        "gossip_menu / gossip_menu_option / npc_text",
    ),
    "item_extended_cost": Domain(
        "item_extended_cost",
        "ItemExtendedCost.dbc",
        ("ItemExtendedCost.dbc",),
    ),
    "talent_dbc": Domain(
        "talent_dbc",
        "talent_dbc / Talent.dbc",
        ("Talent.dbc",),
        ("talent_dbc", "ID"),
    ),
    "charstartoutfit_dbc": Domain(
        "charstartoutfit_dbc",
        "charstartoutfit_dbc / CharStartOutfit.dbc",
        ("CharStartOutfit.dbc",),
        ("charstartoutfit_dbc", "ID"),
    ),
    "skillraceclassinfo_dbc": Domain(
        "skillraceclassinfo_dbc",
        "skillraceclassinfo_dbc / SkillRaceClassInfo.dbc",
        ("SkillRaceClassInfo.dbc",),
        ("skillraceclassinfo_dbc", "ID"),
    ),
    "glyphproperties_dbc": Domain(
        "glyphproperties_dbc",
        "glyphproperties_dbc / GlyphProperties.dbc",
        ("GlyphProperties.dbc",),
        ("glyphproperties_dbc", "ID"),
    ),
    "skilllineability_dbc": Domain(
        "skilllineability_dbc",
        "skilllineability_dbc / SkillLineAbility.dbc",
        ("SkillLineAbility.dbc",),
        ("skilllineability_dbc", "ID"),
    ),
    "spellitemenchantment_dbc": Domain(
        "spellitemenchantment_dbc",
        "spellitemenchantment_dbc / SpellItemEnchantment.dbc",
        ("SpellItemEnchantment.dbc",),
        ("spellitemenchantment_dbc", "ID"),
    ),
    "itemlimitcategory_dbc": Domain(
        "itemlimitcategory_dbc",
        "itemlimitcategory_dbc / ItemLimitCategory.dbc",
        ("ItemLimitCategory.dbc",),
        ("itemlimitcategory_dbc", "ID"),
    ),
}

ALIASES = {
    "item": "item_template",
    "items": "item_template",
    "item_dbc": "item_template",
    "spell": "spell_dbc",
    "spells": "spell_dbc",
    "quest": "quest_template",
    "quests": "quest_template",
    "creature": "creature_template",
    "creatures": "creature_template",
    "npc": "creature_template",
    "npc_template": "creature_template",
    "guid": "creature_guid",
    "spawn_guid": "creature_guid",
    "creature.guid": "creature_guid",
    "display": "creature_display",
    "gossip_menu": "gossip",
    "extended_cost": "item_extended_cost",
    "item_extended_cost": "item_extended_cost",
    "item_enchantment": "spellitemenchantment_dbc",
    "spell_item_enchantment_dbc": "spellitemenchantment_dbc",
    "spellitemenchantment": "spellitemenchantment_dbc",
    "item_limit_category": "itemlimitcategory_dbc",
    "item_limit_category_dbc": "itemlimitcategory_dbc",
    "itemlimitcategory": "itemlimitcategory_dbc",
    "itemlimitcategory_dbc": "itemlimitcategory_dbc",
}


@dataclass(frozen=True)
class Evidence:
    source: str
    path: str
    line: int | None
    detail: str


@dataclass(frozen=True)
class InventoryRecord:
    domain: str
    record_id: int
    line: int
    text: str
    kind: str = "project"


@dataclass(frozen=True)
class ReservedBlock:
    domain: str
    start: int
    end: int
    owner: str
    status: str
    line: int


@dataclass
class CheckResult:
    domain: Domain
    low: int
    high: int
    dbc: list[Evidence]
    sql: list[Evidence]
    inventory: list[Evidence]
    extra: list[Evidence]
    dev: list[Evidence]
    reserved: list[ReservedBlock]
    warnings: list[str]

    @property
    def strong_occupied(self) -> bool:
        return bool(self.dbc or self.inventory or self.dev)

    @property
    def occupied(self) -> bool:
        return bool(self.strong_occupied or self.sql or self.extra)

    @property
    def retired(self) -> bool:
        return any("retir" in block.status.lower() for block in self.reserved)

    @property
    def status(self) -> str:
        if self.retired:
            return "RETIRED"
        if self.strong_occupied:
            return "OCCUPIED"
        if self.reserved:
            return "RESERVED"
        if self.sql or self.extra:
            return "MENTION FOUND (REVIEW)"
        return "NO EVIDENCE FOUND"


def resolve_domain(name: str) -> Domain:
    key = ALIASES.get(name.lower(), name.lower())
    if key not in DOMAINS:
        raise ValueError(
            f"Unknown domain {name!r}; choose one of: " + ", ".join(sorted(DOMAINS))
        )
    return DOMAINS[key]


def parse_id_or_range(spec: str) -> tuple[int, int]:
    token = spec.strip()
    if "-" in token:
        left, right = token.split("-", 1)
        low, high = int(left, 0), int(right, 0)
    else:
        low = high = int(token, 0)
    if low <= 0 or high < low or high > MAX_ID:
        raise ValueError(f"Invalid ID/range: {spec}")
    return low, high


def extract_ids_from_cell(cell: str) -> set[int]:
    """Extract IDs and ranges from an inventory table cell.

    Supported forms include `90010`–`90035`, `90100-90199`, plain
    `90100 – 90199`, and comma-separated lists inside or outside backticks.
    """
    result: set[int] = set()
    cleaned = cell.replace("`", "")
    range_pattern = re.compile(r"(?<!\d)(\d+)\s*[–—-]\s*(\d+)(?!\d)")
    for match in range_pattern.finditer(cleaned):
        start, end = int(match.group(1)), int(match.group(2))
        if end >= start:
            result.update(range(start, end + 1))
    # Individual values (including range endpoints already added above).
    for match in re.finditer(r"(?<!\d)(\d+)(?!\d)", cleaned):
        result.add(int(match.group(1)))
    return result


def domains_for_cell(domain_cell: str) -> set[str]:
    result: set[str] = set()
    tokens = [token.strip().lower() for token in re.findall(r"`([^`]+)`", domain_cell)]
    if not tokens:
        tokens = [
            token.strip().lower()
            for token in re.split(r"[/,]", domain_cell)
            if token.strip()
        ]
    for token in tokens:
        if not token:
            continue
        if token in {"item_template", "item.dbc", "item_dbc"}:
            result.add("item_template")
        elif token in {"spell", "spells", "spell_dbc", "spell.dbc"}:
            result.add("spell_dbc")
        elif token == "quest_template":
            result.add("quest_template")
        elif token == "creature_template":
            result.add("creature_template")
        elif token.startswith("creature.guid"):
            result.add("creature_guid")
        elif token.startswith("creaturedisplayinfo"):
            result.add("creature_display")
        elif token.startswith("gossip") or token.startswith("npc_text"):
            result.add("gossip")
        elif token == "charstartoutfit_dbc":
            result.add("charstartoutfit_dbc")
        elif token == "skillraceclassinfo_dbc":
            result.add("skillraceclassinfo_dbc")
        elif token == "glyphproperties_dbc":
            result.add("glyphproperties_dbc")
        elif token == "skilllineability_dbc":
            result.add("skilllineability_dbc")
        elif token in {"spellitemenchantment_dbc", "spellitemenchantment.dbc", "spell_item_enchantment_dbc"}:
            result.add("spellitemenchantment_dbc")
        elif token in {"itemlimitcategory_dbc", "itemlimitcategory.dbc", "item_limit_category_dbc", "itemlimitcategory"}:
            result.add("itemlimitcategory_dbc")
        elif token in {"talent_dbc", "talent.dbc"}:
            result.add("talent_dbc")
        elif token.startswith("item_extended_cost") or token == "itemextendedcost.dbc":
            result.add("item_extended_cost")
    return result


def section_lines(text: str, heading_prefix: str) -> list[tuple[int, str]]:
    lines = text.splitlines()
    start: int | None = None
    for index, line in enumerate(lines):
        if line.lstrip().startswith(heading_prefix):
            start = index + 1
            break
    if start is None:
        return []
    result: list[tuple[int, str]] = []
    in_fence = False
    for index in range(start, len(lines)):
        line = lines[index]
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if line.startswith("### ") or line.startswith("<a id="):
            break
        result.append((index + 1, line))
    return result


def _table_cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _is_header_or_separator(cells: list[str]) -> bool:
    if not cells:
        return True
    first = cells[0].lower()
    if first.startswith("dominio") or first.startswith("---"):
        return True
    return all(cell and set(cell) <= {"-", ":", " "} for cell in cells)


def load_inventory(
    repo_root: Path,
) -> tuple[list[InventoryRecord], list[ReservedBlock], list[str]]:
    path = repo_root / "docs" / "project" / "CUSTOM-CONTENT.md"
    if not path.exists():
        return [], [], [f"Inventory file not found: {path}"]
    text = path.read_text(encoding="utf-8")
    records: list[InventoryRecord] = []
    warnings: list[str] = []
    sections = (
        ("### Identificadores propios", "project", 4),
        ("### Identificadores de módulos externos", "external", 4),
        ("### Registros existentes modificados", "modified", 4),
    )
    for heading, kind, min_cells in sections:
        for line_no, line in section_lines(text, heading):
            if not line.strip().startswith("|"):
                continue
            cells = _table_cells(line)
            if _is_header_or_separator(cells):
                continue
            if len(cells) < min_cells:
                warnings.append(
                    f"CUSTOM-CONTENT.md:{line_no}: cannot parse table row in {heading!r}"
                )
                continue
            domains = domains_for_cell(cells[0])
            ids = extract_ids_from_cell(cells[1])
            if not ids:
                if kind == "project":
                    warnings.append(
                        f"CUSTOM-CONTENT.md:{line_no}: empty IDs in {heading!r}"
                    )
                continue
            if not domains:
                if kind == "modified":
                    # The modified-records table also lists non-ID tables such
                    # as reference_loot_template; skip those without noise.
                    continue
                warnings.append(
                    f"CUSTOM-CONTENT.md:{line_no}: unrecognized domain in {heading!r}"
                )
                continue
            for domain in domains:
                for record_id in sorted(ids):
                    records.append(
                        InventoryRecord(
                            domain, record_id, line_no, line.strip(), kind
                        )
                    )

    blocks: list[ReservedBlock] = []
    for line_no, line in section_lines(text, "### Bloques reservados"):
        if not line.strip().startswith("|"):
            continue
        cells = _table_cells(line)
        if _is_header_or_separator(cells):
            continue
        if len(cells) < 4:
            warnings.append(
                f"CUSTOM-CONTENT.md:{line_no}: cannot parse reserved-block row"
            )
            continue
        domains = domains_for_cell(cells[0])
        ids = extract_ids_from_cell(cells[1])
        if not ids:
            warnings.append(
                f"CUSTOM-CONTENT.md:{line_no}: empty IDs in reserved-block row"
            )
            continue
        if not domains:
            warnings.append(
                f"CUSTOM-CONTENT.md:{line_no}: unrecognized domain in reserved-block row"
            )
            continue
        start, end = min(ids), max(ids)
        for domain in domains:
            blocks.append(
                ReservedBlock(domain, start, end, cells[2], cells[3], line_no)
            )
    return records, blocks, warnings


def sql_files(repo_root: Path) -> list[Path]:
    root = repo_root / "data" / "sql" / "custom"
    if not root.exists():
        return []
    return sorted(root.rglob("*.sql"))


def scan_sql_for_range(
    files: Iterable[Path], repo_root: Path, low: int, high: int
) -> list[Evidence]:
    evidence: list[Evidence] = []
    number_pattern = re.compile(r"(?<![A-Za-z0-9_])(\d+)(?![A-Za-z0-9_])")
    for path in files:
        try:
            lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
        except OSError:
            continue
        for line_no, line in enumerate(lines, 1):
            code = line.split("--", 1)[0]
            numbers = {
                int(token)
                for token in number_pattern.findall(code)
                if low <= int(token) <= high
            }
            for number in sorted(numbers):
                evidence.append(
                    Evidence(
                        "sql",
                        str(path.relative_to(repo_root)).replace("\\", "/"),
                        line_no,
                        f"{number}: {line.strip()[:240]}",
                    )
                )
    return evidence


def scan_text_paths_for_range(
    paths: Iterable[Path], repo_root: Path, low: int, high: int
) -> list[Evidence]:
    evidence: list[Evidence] = []
    number_pattern = re.compile(r"(?<![0-9])(\d+)(?![0-9])")
    extensions = {".sql", ".md", ".txt", ".lua", ".json", ".csv", ".tsv"}
    seen: set[Path] = set()
    for raw_path in paths:
        path = raw_path if raw_path.is_absolute() else repo_root / raw_path
        if not path.exists():
            continue
        candidates = [path] if path.is_file() else sorted(path.rglob("*"))
        for candidate in candidates:
            if not candidate.is_file() or candidate in seen:
                continue
            if candidate.suffix.lower() not in extensions:
                continue
            seen.add(candidate)
            try:
                data = candidate.read_bytes()
            except OSError:
                continue
            if b"\x00" in data or len(data) > 2_000_000:
                continue
            text = data.decode("utf-8", errors="ignore")
            for line_no, line in enumerate(text.splitlines(), 1):
                code = line.split("--", 1)[0]
                numbers = {
                    int(token)
                    for token in number_pattern.findall(code)
                    if low <= int(token) <= high
                }
                for number in sorted(numbers):
                    evidence.append(
                        Evidence(
                            "extra",
                            str(candidate.relative_to(repo_root)).replace("\\", "/")
                            if candidate.is_relative_to(repo_root)
                            else str(candidate),
                            line_no,
                            f"{number}: {line.strip()[:240]}",
                        )
                    )
    return evidence


def scan_dbc(
    repo_root: Path,
    domain: Domain,
    low: int,
    high: int,
    warnings: list[str],
) -> list[Evidence]:
    evidence: list[Evidence] = []
    for filename in domain.dbc_files:
        path = repo_root / "dbc" / filename
        if not path.exists():
            warnings.append(f"Tracked DBC not found: {path}")
            continue
        dbc = read_dbc(path)
        for key, _ in dbc.records:
            if low <= key <= high:
                evidence.append(
                    Evidence(
                        "dbc",
                        f"dbc/{filename}",
                        None,
                        f"first-field value {key}",
                    )
                )
    return evidence


def scan_reserved(
    blocks: Iterable[ReservedBlock], domain: Domain, low: int, high: int
) -> list[ReservedBlock]:
    return [
        block
        for block in blocks
        if block.domain == domain.name and block.start <= high and block.end >= low
    ]


def scan_dev(
    domain: Domain,
    low: int,
    high: int,
    login_path: str,
) -> tuple[list[Evidence], list[str]]:
    warnings: list[str] = []
    if domain.db_table is None:
        warnings.append("DEV check skipped: domain has no mapped world table.")
        return [], warnings
    table, column = domain.db_table
    query = f"SELECT `{column}` FROM `{table}` WHERE `{column}` BETWEEN {low} AND {high}"
    command = [
        "mysql",
        f"--login-path={login_path}",
        "--batch",
        "--skip-column-names",
        "--database=acore_world",
        "-e",
        query,
    ]
    try:
        completed = subprocess.run(
            command, capture_output=True, text=True, check=False, timeout=30
        )
    except FileNotFoundError:
        raise DBCError("DEV check requested but `mysql` is not available in PATH")
    except subprocess.TimeoutExpired:
        raise DBCError("DEV check timed out after 30 seconds")
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout).strip()
        raise DBCError(f"DEV query failed: {detail}")
    evidence: list[Evidence] = []
    for line in completed.stdout.splitlines():
        value = line.strip()
        if not value:
            continue
        try:
            record_id = int(value)
        except ValueError:
            continue
        if low <= record_id <= high:
            evidence.append(
                Evidence(
                    "dev",
                    f"acore_world.{table}.{column}",
                    None,
                    f"row value {record_id}",
                )
            )
    return evidence, warnings


def evidence_from_inventory(
    records: Iterable[InventoryRecord], domain: Domain, low: int, high: int
) -> list[Evidence]:
    return [
        Evidence(
            f"inventory/{record.kind}",
            "docs/project/CUSTOM-CONTENT.md",
            record.line,
            record.text[:240],
        )
        for record in records
        if record.domain == domain.name and low <= record.record_id <= high
    ]


def perform_check(
    repo_root: Path,
    domain: Domain,
    low: int,
    high: int,
    *,
    extra_search: Iterable[Path] = (),
    dev: bool = False,
    login_path: str = "azeroth-dev",
) -> CheckResult:
    inventory_records, blocks, warnings = load_inventory(repo_root)
    dbc = scan_dbc(repo_root, domain, low, high, warnings)
    sql = scan_sql_for_range(sql_files(repo_root), repo_root, low, high) if domain.sql_scan else []
    inventory = evidence_from_inventory(inventory_records, domain, low, high)
    extra = scan_text_paths_for_range(extra_search, repo_root, low, high)
    reserved = scan_reserved(blocks, domain, low, high)
    dev_evidence: list[Evidence] = []
    if dev:
        dev_evidence, dev_warnings = scan_dev(domain, low, high, login_path)
        warnings.extend(dev_warnings)
    return CheckResult(
        domain, low, high, dbc, sql, inventory, extra, dev_evidence, reserved, warnings
    )


def format_range(low: int, high: int) -> str:
    return str(low) if low == high else f"{low}-{high}"


def print_check_human(result: CheckResult) -> None:
    print(f"Namespace: {result.domain.name} ({result.domain.label})")
    print(f"Query:     {format_range(result.low, result.high)}")
    print(f"Status:    {result.status}")
    sections = (
        ("Tracked DBC", result.dbc),
        ("Project SQL", result.sql),
        ("Inventory / external / modified registry", result.inventory),
        ("Extra search", result.extra),
        ("DEV", result.dev),
    )
    for title, entries in sections:
        if not entries:
            continue
        print(f"{title}:")
        for entry in entries[:20]:
            location = entry.path + (f":{entry.line}" if entry.line else "")
            print(f"  - {location} ({entry.detail})")
        if len(entries) > 20:
            print(f"  ... {len(entries) - 20} more match(es)")
    if result.reserved:
        print("Reserved blocks:")
        for block in result.reserved:
            print(
                f"  - {block.start}-{block.end} owner={block.owner} "
                f"status={block.status} line={block.line}"
            )
    for warning in result.warnings:
        print(f"WARNING: {warning}")
    if result.status == "MENTION FOUND (REVIEW)":
        print(
            "NOTE: a textual SQL/text mention was found but is not a strong "
            "namespace match. Inspect the context before deciding."
        )
    if result.status == "NO EVIDENCE FOUND":
        print(
            "NOTE: no evidence found is not a reservation. Check modules, "
            "upstream data and DEV before allocating."
        )


def command_check(args: argparse.Namespace) -> int:
    repo_root = Path(args.repo_root).resolve()
    domain = resolve_domain(args.domain)
    low, high = parse_id_or_range(args.id if args.id is not None else args.range)
    result = perform_check(
        repo_root,
        domain,
        low,
        high,
        extra_search=args.extra_search,
        dev=args.dev,
        login_path=args.mysql_login_path,
    )
    if args.json:
        print(
            json.dumps(
                {
                    "domain": domain.name,
                    "label": domain.label,
                    "query": {"low": low, "high": high},
                    "status": result.status,
                    "occupied": result.occupied,
                    "strong_occupied": result.strong_occupied,
                    "reserved": [
                        {
                            "start": block.start,
                            "end": block.end,
                            "owner": block.owner,
                            "status": block.status,
                            "line": block.line,
                        }
                        for block in result.reserved
                    ],
                    "evidence": {
                        "dbc": [vars(item) for item in result.dbc],
                        "sql": [vars(item) for item in result.sql],
                        "inventory": [vars(item) for item in result.inventory],
                        "extra": [vars(item) for item in result.extra],
                        "dev": [vars(item) for item in result.dev],
                    },
                    "warnings": result.warnings,
                    "note": "No evidence found is not a reservation; verify DEV and modules before allocation.",
                },
                indent=2,
                ensure_ascii=False,
            )
        )
    else:
        print_check_human(result)
    return 1 if result.status in {"OCCUPIED", "RESERVED", "RETIRED", "MENTION FOUND (REVIEW)"} else 0


def static_range_has_evidence(
    repo_root: Path,
    domain: Domain,
    low: int,
    high: int,
    inventory_records: list[InventoryRecord],
    blocks: list[ReservedBlock],
) -> tuple[bool, list[str]]:
    """Use namespace-specific evidence for block suggestions.

    Raw SQL text is intentionally not used here: a SQL file contains IDs for
    many namespaces and cross-domain numeric overlap is allowed. The check
    command still reports SQL mentions for human/agent review.
    """
    warnings: list[str] = []
    if scan_dbc(repo_root, domain, low, high, warnings):
        return True, warnings
    if evidence_from_inventory(inventory_records, domain, low, high):
        return True, warnings
    if scan_reserved(blocks, domain, low, high):
        return True, warnings
    return False, warnings


def align_up(value: int, size: int) -> int:
    return ((value + size - 1) // size) * size


def command_suggest(args: argparse.Namespace) -> int:
    repo_root = Path(args.repo_root).resolve()
    domain = resolve_domain(args.domain)
    if args.size <= 0:
        raise ValueError("--size must be greater than zero")
    inventory_records, blocks, inventory_warnings = load_inventory(repo_root)
    project_ids = [
        record.record_id
        for record in inventory_records
        if record.domain == domain.name and record.kind == "project"
    ]
    floor = (max(project_ids) + 1) if project_ids else DEFAULT_START
    candidate = align_up(floor, args.size)
    if args.start is not None:
        if args.start <= 0:
            raise ValueError("--start must be greater than zero")
        candidate = align_up(args.start, args.size)

    attempts = 0
    suggestion_warnings = list(inventory_warnings)
    while candidate + args.size - 1 <= MAX_ID:
        high = candidate + args.size - 1
        attempts += 1
        occupied, candidate_warnings = static_range_has_evidence(
            repo_root, domain, candidate, high, inventory_records, blocks
        )
        for warning in candidate_warnings:
            if warning not in suggestion_warnings:
                suggestion_warnings.append(warning)
        if not occupied:
            block = f"{candidate}-{high}"
            mentions = (
                scan_sql_for_range(
                    sql_files(repo_root), repo_root, candidate, high
                )
                if domain.sql_scan
                else []
            )
            if args.json:
                print(
                    json.dumps(
                        {
                            "domain": domain.name,
                            "label": domain.label,
                            "size": args.size,
                            "block": {"start": candidate, "end": high},
                            "attempts": attempts,
                            "warnings": suggestion_warnings,
                            "sql_mention_count": len(mentions),
                            "sql_mentions": [vars(item) for item in mentions[:50]],
                            "note": "Candidate only; review SQL/text mentions and verify DEV, modules and upstream data before recording it as a reserved block.",
                        },
                        indent=2,
                    )
                )
            else:
                print(f"Namespace: {domain.name} ({domain.label})")
                print(f"Size:      {args.size}")
                print(f"Candidate: {block}")
                for warning in suggestion_warnings:
                    print(f"WARNING: {warning}")
                print(
                    f"SQL mentions for review: {len(mentions)} "
                    "(may belong to other namespaces; do not treat as a collision by itself)"
                )
                for entry in mentions[:5]:
                    location = entry.path + (f":{entry.line}" if entry.line else "")
                    print(f"  - {location} ({entry.detail})")
                if len(mentions) > 5:
                    print(f"  ... {len(mentions) - 5} more mention(s)")
                print(
                    "NOTE: candidate only; verify DEV, modules and upstream data "
                    "before recording it as a reserved block."
                )
            return 0
        candidate += args.size

    raise DBCError("No candidate block found below the 32-bit ID limit")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Check project custom IDs or suggest a new reserved block.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Supported domains:\n  "
            + "\n  ".join(sorted(DOMAINS))
            + "\n\nDomains without a single world table (for example gossip) "
            "skip the automatic --dev query and require manual DEV inspection.\n"
            "To add a namespace, extend DOMAINS/ALIASES in this script and its "
            "inventory-table parsing/tests; document it in CUSTOM-CONTENT.md."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    check = sub.add_parser("check", help="Check whether an ID/range is occupied")
    check.add_argument("--domain", required=True, help="Namespace to inspect")
    group = check.add_mutually_exclusive_group(required=True)
    group.add_argument("--id", help="Single ID")
    group.add_argument("--range", help="Inclusive ID range, e.g. 90100-90199")
    check.add_argument("--repo-root", type=Path, default=REPO_ROOT_DEFAULT)
    check.add_argument(
        "--extra-search",
        action="append",
        type=Path,
        default=[],
        help="Additional file/directory to scan (repeatable).",
    )
    check.add_argument("--dev", action="store_true", help="Also query acore_world via mysql")
    check.add_argument("--mysql-login-path", default="azeroth-dev")
    check.add_argument("--json", action="store_true")
    check.set_defaults(func=command_check)

    suggest = sub.add_parser("suggest", help="Suggest an aligned free block")
    suggest.add_argument("--domain", required=True, help="Namespace to inspect")
    suggest.add_argument("--size", type=int, default=100, help="Block size/alignment")
    suggest.add_argument("--start", type=int, help="Minimum candidate start (aligned up)")
    suggest.add_argument("--repo-root", type=Path, default=REPO_ROOT_DEFAULT)
    suggest.add_argument("--json", action="store_true")
    suggest.set_defaults(func=command_suggest)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        return args.func(args)
    except (DBCError, ValueError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
