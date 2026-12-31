#!/usr/bin/env python3
"""Validate a profession recipe feature contract from tracked repository assets.

The validator is intentionally data-driven via a JSON spec so future
professions (Cooking, Engineering, Tailoring, ...) can reuse the checks without
copying a bespoke test script.  It verifies only tracked source/SQL/DBC/MPQ
assets; live database application, server deployment and in-game behavior
remain human steps.

Checks include:
- SQL manifest registration, transaction/idempotent owned-range cleanup;
- new recipe/item/localization/trainer/SLA/enchantment IDs and row counts;
- ``EffectItemType_1`` recipe -> item bijection and item metadata mapping;
- reagent array coherence;
- ``trainer_spell`` rows for the configured trainers, including per-trainer
  recipe sets (``trainer_recipe_sets``);
- classic skill caps/threshold curves (``classic_skill_cap`` /
  ``classic_skill_thresholds``), recipe-item visibility (``Flags=64``, no
  ``ITEM_FLAG_HIDE_UNUSABLE_RECIPE``), unbound recipe drops without loot
  conditions and recipe-drop chances inside the project 30-50% band;
- ``DisenchantID``/``RequiredDisenchantSkill`` coherence for q1-q3 items;
- optional profession bag (``container_items``) and multi-stat permanent
  enhancement (``permanent_enhancements``) contracts;
- optional leveling mastery contract (``mastery``): one or more quality-4 BoP
  crafted alternatives per tier (``alternatives`` with optional
  ``display_id``), BoP patterns (``Flags=64``) delivered as fixed quest rewards,
  class-12 BoP quest items, 100% boss loot rows, master NPC
  template/model/locale/spawn, bilingual quest chains with
  ``RequiredSkillID``/``RequiredSkillPoints`` in ``quest_template_addon``,
  trainer ``npcflag`` updates and native proc/use/enchantment mechanics;
- SQL overlay vs tracked DBC equality, including the real 3.3.5a esES locale
  slot and the duplicated SQL ``*_Lang_esES`` labeled column;
- existing-update scope, value verification, and rollback documentation;
- client MPQ member lookup/content parity and locale patch parity.

Examples:
    python3 scripts/agent/validate_profession_feature.py \\
        --spec scripts/agent/profession_specs/classic-blacksmithing-1-300.json
"""

from __future__ import annotations

import argparse
import json
import re
import struct
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Mapping

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT_DEFAULT = SCRIPT_DIR.parents[1]
sys.path.insert(0, str(SCRIPT_DIR.parent))

from lib.dbc_locales import (  # noqa: E402
    DBC_LOCALE_SLOTS,
    ITEM_LIMIT_CATEGORY_LOCALE_GROUPS,
    SPELL_ITEM_ENCHANTMENT_LOCALE_GROUPS,
    SPELL_LOCALE_GROUPS,
    SQL_LOCALE_LABEL_SLOTS,
    read_dbc_string,
)
from lib.mpq import MPQArchive, MPQError  # noqa: E402
from lib.sql_dump import (  # noqa: E402
    SQLFile,
    SQLParseError,
    condition_matches,
    parse_sql_file,
)
from lib.wdbc import DBCError, DBCFile, read_dbc, unpack_record  # noqa: E402

ID_COLUMN = {
    "item_template": "entry",
    "item_template_locale": "ID",
    "item_dbc": "ID",
    "spell_dbc": "ID",
    "skilllineability_dbc": "ID",
    "spellitemenchantment_dbc": "ID",
    "itemlimitcategory_dbc": "ID",
}

TABLE_DBC = {
    "item_dbc": "Item.dbc",
    "spell_dbc": "Spell.dbc",
    "skilllineability_dbc": "SkillLineAbility.dbc",
    "spellitemenchantment_dbc": "SpellItemEnchantment.dbc",
    "itemlimitcategory_dbc": "ItemLimitCategory.dbc",
}

TABLE_LOCALE_GROUPS: dict[str, dict[str, int]] = {
    "spell_dbc": SPELL_LOCALE_GROUPS,
    "spellitemenchantment_dbc": SPELL_ITEM_ENCHANTMENT_LOCALE_GROUPS,
    "itemlimitcategory_dbc": ITEM_LIMIT_CATEGORY_LOCALE_GROUPS,
}

ROOT_PATCH_DBC_TABLES = (
    "item_dbc",
    "skilllineability_dbc",
    "spellitemenchantment_dbc",
    "itemlimitcategory_dbc",
)

MASTERY_PATTERN_PREFIXES = {
    164: ("Plans: ", "Planos: "),
    165: ("Pattern: ", "Patrón: "),
    197: ("Pattern: ", "Patrón: "),
    171: ("Recipe: ", "Receta: "),
    202: ("Schematic: ", "Esquema: "),
    755: ("Design: ", "Boceto: "),
    333: ("Formula: ", "Fórmula: "),
}

TRAINER_REAGENT_COLUMNS = {
    *[f"Reagent_{index}" for index in range(1, 9)],
    *[f"ReagentCount_{index}" for index in range(1, 9)],
}


def _range_ids(value: Any, label: str) -> set[int]:
    if (
        not isinstance(value, list)
        or len(value) != 2
        or not all(isinstance(item, int) for item in value)
        or value[0] > value[1]
    ):
        raise ValueError(f"{label} must be [start, end] integers")
    return set(range(value[0], value[1] + 1))


def _range_or_ranges_ids(value: Any, label: str) -> set[int]:
    if isinstance(value, list) and value and all(
        isinstance(item, (list, tuple)) for item in value
    ):
        ids: set[int] = set()
        for index, entry in enumerate(value):
            ids |= _range_ids(entry, f"{label}[{index}]")
        return ids
    return _range_ids(value, label)


def expected_disenchant(
    quality: int, item_level: int, item_class: int, subclass: int
) -> tuple[int, int]:
    """Return the verified 3.3.5a disenchant pair for qualities 1-4.

    Only equipment (class 2 weapons and class 4 armor) can be disenchanted.
    Quality-4 normal disenchantable equipment in item-level band 61-85 uses
    (65, 225); items with no-disenchant flags/PvP items can legitimately use
    (0, -1) in that band. Other classes/bands remain non-disenchantable.
    """

    if item_class not in (2, 4):
        return 0, -1
    if quality == 4:
        # Verified against 3.3.5a base equipment (e.g. rings 18543 and 20600,
        # armor 22652/22661/22664/22669, weapons up to ilvl 79): normal
        # quality-4 equipment in item level 61-85 uses (65, 225).
        if 61 <= item_level <= 85:
            return 65, 225
        return 0, -1
    if quality not in (2, 3):
        return 0, -1
    is_weapon_or_shield = item_class == 2 or (item_class == 4 and subclass == 6)
    if quality == 2:
        if item_level <= 15:
            tier, required = 1, 1
        else:
            tier = min(11, (item_level - 16) // 5 + 2)
            required = max(1, (tier - 2) * 25)
        disenchant_id = tier + (20 if is_weapon_or_shield else 0)
        return disenchant_id, required
    tiers = [
        (17, 32, 25),
        (25, 41, 25),
        (30, 42, 50),
        (35, 43, 75),
        (40, 44, 100),
        (45, 45, 125),
        (50, 46, 150),
        (55, 47, 175),
        (60, 48, 200),
    ]
    for upper, disenchant_id, required in tiers:
        if item_level <= upper:
            return disenchant_id, required
    return 48, 225


def _numeric_matches(sql_value: Any, dbc_value: int) -> bool:
    if isinstance(sql_value, bool):
        sql_value = int(sql_value)
    if isinstance(sql_value, int):
        return (sql_value & 0xFFFFFFFF) == dbc_value
    if isinstance(sql_value, float):
        return (
            struct.unpack("<I", struct.pack("<f", sql_value))[0] == dbc_value
        )
    return False


def _single_equality_target(where: str, column: str) -> int | None:
    pattern = rf"^`?{re.escape(column)}`?\s*=\s*(-?\d+)\s*$"
    match = re.match(pattern, where.strip())
    if not match:
        return None
    return int(match.group(1))


def _where_equality_target(where: str, column: str) -> int | None:
    """Extract `column = <int>` from a WHERE clause that may also have ANDs."""
    pattern = (
        rf"(?:^|\bAND\b)\s*`?{re.escape(column)}`?\s*=\s*(-?\d+)"
        rf"(?=\s*(?:\bAND\b|$))"
    )
    match = re.search(pattern, where.strip(), re.IGNORECASE)
    if not match:
        return None
    return int(match.group(1))


def _parse_trainer_spell_where(where: str) -> tuple[int, tuple[int, ...]] | None:
    """Require the exact `SpellId = <id> AND TrainerId IN (...)` shape.

    Returns `(spell_id, sorted_trainer_ids)` or ``None`` when the WHERE clause
    contains extra predicates, an OR, a non-IN trainer predicate or malformed
    trainer IDs. This keeps existing trainer updates bounded to the spec's
    configured trainer templates instead of accepting any clause containing
    the word ``TrainerId``.
    """
    id_list = r"\d+(?:\s*,\s*\d+)*"
    patterns = (
        rf"`?SpellId`?\s*=\s*(-?\d+)\s+AND\s+`?TrainerId`?\s+IN\s*\(\s*({id_list})\s*\)",
        rf"`?TrainerId`?\s+IN\s*\(\s*({id_list})\s*\)\s+AND\s+`?SpellId`?\s*=\s*(-?\d+)",
    )
    text = where.strip()
    for index, pattern in enumerate(patterns):
        match = re.fullmatch(pattern, text, re.IGNORECASE)
        if not match:
            continue
        if index == 0:
            spell_text, trainer_text = match.group(1), match.group(2)
        else:
            trainer_text, spell_text = match.group(1), match.group(2)
        trainer_ids = tuple(
            sorted(int(part.strip()) for part in trainer_text.split(","))
        )
        return int(spell_text), trainer_ids
    return None


class ProfessionValidator:
    def __init__(self, repo_root: Path, spec_path: Path):
        self.repo_root = repo_root
        self.spec_path = spec_path
        self.spec = json.loads(spec_path.read_text(encoding="utf-8"))
        self.failures: list[str] = []
        self.summary: dict[str, Any] = {}
        self._dbc_cache: dict[str, DBCFile] = {}
        self._dbc_map_cache: dict[str, dict[int, bytes]] = {}
        self.new_sql: SQLFile | None = None
        self.table_rows: dict[str, list[dict[str, Any]]] = {}
        self.table_columns: dict[str, tuple[str, ...]] = {}
        self.ranges: dict[str, set[int]] = {}
        self.recipe_ids: set[int] = set()
        self.items: dict[int, dict[str, Any]] = {}
        self.item_locales: dict[int, dict[str, Any]] = {}
        self.spells: dict[int, dict[str, Any]] = {}
        self.slas_by_spell: dict[int, dict[str, Any]] = {}
        self.recipe_item_ids: set[int] = set()
        self.material_ids: set[int] = set()
        self.trainer_recipe_ids: set[int] = set()
        self.trainer_recipe_ids_by_trainer: dict[int, set[int]] = {}
        self.produced_item_ids: set[int] = set()
        self.vendor_recipes: dict[int, dict[str, Any]] = {}
        self.recipe_drops: dict[int, dict[str, Any]] = {}
        self.recipe_style = "create_item"
        self.existing_formula_spells: dict[int, int] = {}
        self.scroll_item_ids: set[int] = set()
        self.auxiliary_spells: dict[int, dict[str, Any]] = {}
        self.enchanting_recipes: dict[int, dict[str, Any]] = {}
        self.existing_enchantment_clones: dict[int, dict[str, Any]] = {}
        self.mastery: dict[str, Any] | None = None
        self.mastery_tiers: dict[str, dict[str, Any]] = {}
        self.mastery_recipe_ids: set[int] = set()
        self.mastery_pattern_ids: set[int] = set()
        self.mastery_crafted_item_ids: set[int] = set()
        self.mastery_quest_item_ids: set[int] = set()
        self.mastery_quest_ids: set[int] = set()
        self.mastery_breadcrumb_trainers: list[int] = []
        self.mastery_recipe_by_id: dict[int, dict[str, Any]] = {}

    def fail(self, message: str) -> None:
        self.failures.append(message)

    def path(self, relative: str) -> Path:
        return self.repo_root / relative

    def load_dbc(self, name: str) -> DBCFile | None:
        if name in self._dbc_cache:
            return self._dbc_cache[name]
        path = self.path(self.spec.get("dbc_dir", "dbc")) / name
        if not path.is_file():
            self.fail(f"missing DBC file: {path}")
            return None
        try:
            dbc = read_dbc(path)
        except DBCError as exc:
            self.fail(f"invalid DBC {name}: {exc}")
            return None
        self._dbc_cache[name] = dbc
        try:
            self._dbc_map_cache[name] = dbc.id_map()
        except DBCError as exc:
            self.fail(f"duplicate IDs in {name}: {exc}")
            self._dbc_map_cache[name] = {}
        return dbc

    def run(self) -> None:
        if not isinstance(self.spec, dict):
            raise ValueError("spec must be a JSON object")
        self._validate_spec_basics()
        self._check_manifest()
        self._validate_new_sql()
        if self.new_sql is not None:
            self._validate_new_items()
            self._validate_recipes_and_trainers()
            self._validate_skilllineability()
            self._validate_enchantments()
            self._validate_enchanting_content()
            self._validate_dbc_overlays()
            self._validate_mastery()
            self._validate_existing_updates()
            self._validate_client_patches()
            self._validate_rollback_documentation()
        self._fill_summary()

    # ---------- spec / manifest ----------

    def _validate_spec_basics(self) -> None:
        spec = self.spec
        for key in ("feature", "feature_doc", "skill_line_id", "trainer_ids", "ranges", "recipe_spell_range", "sql"):
            if key not in spec:
                raise ValueError(f"spec missing required key {key!r}")
        if not isinstance(spec["ranges"], dict) or not spec["ranges"]:
            raise ValueError("spec ranges must be a non-empty object")
        self.ranges = {
            table: _range_or_ranges_ids(value, f"ranges.{table}")
            for table, value in spec["ranges"].items()
        }
        self.recipe_ids = _range_ids(spec["recipe_spell_range"], "recipe_spell_range")
        extra_recipe_ranges = spec.get("extra_recipe_spell_ranges", [])
        if not isinstance(extra_recipe_ranges, list):
            raise ValueError("extra_recipe_spell_ranges must be a list of [start, end] ranges")
        for index, value in enumerate(extra_recipe_ranges):
            extra_ids = _range_ids(value, f"extra_recipe_spell_ranges[{index}]")
            if self.recipe_ids & extra_ids:
                raise ValueError(
                    f"extra_recipe_spell_ranges[{index}] overlaps recipe_spell_range"
                )
            self.recipe_ids |= extra_ids
        if spec.get("recipe_item_ranges") is not None:
            raw_recipe_item_ranges = spec["recipe_item_ranges"]
            if not isinstance(raw_recipe_item_ranges, list) or not raw_recipe_item_ranges:
                raise ValueError("recipe_item_ranges must be a non-empty list of [start, end] ranges")
            self.recipe_item_ids = set()
            for index, value in enumerate(raw_recipe_item_ranges):
                self.recipe_item_ids |= _range_ids(value, f"recipe_item_ranges[{index}]")
        else:
            self.recipe_item_ids = (
                _range_ids(spec["recipe_item_range"], "recipe_item_range")
                if spec.get("recipe_item_range")
                else set()
            )
        self.material_ids = {int(value) for value in spec.get("material_ids", [])}
        self.recipe_style = spec.get("recipe_style", "create_item")
        if self.recipe_style not in ("create_item", "enchanting"):
            raise ValueError(f"unsupported recipe_style: {self.recipe_style!r}")
        self.recipe_item_subclass = int(spec.get("recipe_item_subclass", 10))
        self.classic_skill_cap = (
            int(spec["classic_skill_cap"])
            if spec.get("classic_skill_cap") is not None
            else None
        )
        raw_skill_thresholds = spec.get("classic_skill_thresholds")
        if raw_skill_thresholds is not None:
            if (
                not isinstance(raw_skill_thresholds, list)
                or len(raw_skill_thresholds) != 2
                or not all(
                    isinstance(value, int) and value >= 0
                    for value in raw_skill_thresholds
                )
                or raw_skill_thresholds[0] >= raw_skill_thresholds[1]
            ):
                raise ValueError(
                    "classic_skill_thresholds must be [low_offset, high_offset] integers with low < high"
                )
            if self.classic_skill_cap is None:
                raise ValueError(
                    "classic_skill_thresholds requires classic_skill_cap"
                )
            self.classic_skill_thresholds = (
                int(raw_skill_thresholds[0]),
                int(raw_skill_thresholds[1]),
            )
        else:
            self.classic_skill_thresholds = None
        self.recipe_item_binding_overrides = {
            int(key): int(value)
            for key, value in spec.get("recipe_item_binding_overrides", {}).items()
        }
        raw_trainer_sets = spec.get("trainer_recipe_sets")
        if raw_trainer_sets is not None:
            if spec.get("trainer_recipe_ranges") or spec.get("trainer_recipe_range"):
                raise ValueError(
                    "trainer_recipe_sets cannot be combined with trainer_recipe_range(s)"
                )
            if not isinstance(raw_trainer_sets, Mapping) or not raw_trainer_sets:
                raise ValueError("trainer_recipe_sets must be a non-empty object")
            sets_by_trainer: dict[int, set[int]] = {}
            for key, ranges in raw_trainer_sets.items():
                try:
                    trainer_id = int(key)
                except (TypeError, ValueError) as exc:
                    raise ValueError(
                        f"trainer_recipe_sets key must be an integer trainer ID: {key!r}"
                    ) from exc
                if not isinstance(ranges, list) or not ranges:
                    raise ValueError(
                        f"trainer_recipe_sets[{key}] must be a non-empty list of ranges"
                    )
                ids: set[int] = set()
                for index, value in enumerate(ranges):
                    ids |= _range_ids(value, f"trainer_recipe_sets[{key}][{index}]")
                if trainer_id in sets_by_trainer:
                    raise ValueError(f"duplicate trainer_recipe_sets trainer ID {trainer_id}")
                sets_by_trainer[trainer_id] = ids
            self.trainer_recipe_ids = set().union(*sets_by_trainer.values())
            self.trainer_recipe_ids_by_trainer = sets_by_trainer
        elif spec.get("trainer_recipe_ranges"):
            trainer_ids: set[int] = set()
            for index, value in enumerate(spec["trainer_recipe_ranges"]):
                trainer_ids |= _range_ids(value, f"trainer_recipe_ranges[{index}]")
            self.trainer_recipe_ids = trainer_ids
        elif spec.get("trainer_recipe_range"):
            self.trainer_recipe_ids = _range_ids(
                spec["trainer_recipe_range"], "trainer_recipe_range"
            )
        else:
            self.trainer_recipe_ids = set(self.recipe_ids)
        raw_trainer_abilities = spec.get("trainer_required_abilities", {})
        if not isinstance(raw_trainer_abilities, Mapping):
            raise ValueError("trainer_required_abilities must be an object")
        self.trainer_required_abilities = {
            int(key): int(value) for key, value in raw_trainer_abilities.items()
        }
        raw_scope_enchantments = spec.get("scope_enchantments", {})
        if not isinstance(raw_scope_enchantments, Mapping):
            raise ValueError("scope_enchantments must be an object")
        self.scope_enchantments = {
            int(key): dict(value) for key, value in raw_scope_enchantments.items()
        }
        raw_vendor = spec.get("vendor_recipes", {})
        if not isinstance(raw_vendor, Mapping):
            raise ValueError("vendor_recipes must be an object")
        self.vendor_recipes = {int(key): dict(value) for key, value in raw_vendor.items()}
        raw_drops = spec.get("recipe_drops", {})
        if not isinstance(raw_drops, Mapping):
            raise ValueError("recipe_drops must be an object")
        self.recipe_drops = {int(key): dict(value) for key, value in raw_drops.items()}
        if self.recipe_style == "enchanting":
            raw_existing_formula = spec.get("existing_formula_spells", {})
            if not isinstance(raw_existing_formula, Mapping):
                raise ValueError("existing_formula_spells must be an object")
            self.existing_formula_spells = {
                int(key): int(value) for key, value in raw_existing_formula.items()
            }
            raw_scroll_range = spec.get("scroll_item_range")
            if raw_scroll_range is None:
                raise ValueError("enchanting spec requires scroll_item_range")
            self.scroll_item_ids = _range_ids(raw_scroll_range, "scroll_item_range")
            raw_aux = spec.get("auxiliary_spells", {})
            if not isinstance(raw_aux, Mapping):
                raise ValueError("auxiliary_spells must be an object")
            self.auxiliary_spells = {
                int(key): dict(value) for key, value in raw_aux.items()
            }
            raw_recipes = spec.get("enchanting_recipes", {})
            if not isinstance(raw_recipes, Mapping):
                raise ValueError("enchanting_recipes must be an object")
            self.enchanting_recipes = {
                int(key): dict(value) for key, value in raw_recipes.items()
            }
            raw_clones = spec.get("existing_enchantment_clones", {})
            if not isinstance(raw_clones, Mapping):
                raise ValueError("existing_enchantment_clones must be an object")
            self.existing_enchantment_clones = {
                int(key): dict(value) for key, value in raw_clones.items()
            }
        raw_mastery = spec.get("mastery")
        if raw_mastery is not None:
            if not isinstance(raw_mastery, Mapping):
                raise ValueError("mastery must be an object")
            tiers_raw = raw_mastery.get("tiers")
            if not isinstance(tiers_raw, Mapping) or set(tiers_raw) != {"t1", "t2"}:
                raise ValueError("mastery.tiers must contain exactly t1 and t2")
            tiers: dict[str, dict[str, Any]] = {}

            def parse_tier_option(raw_option: Any, label: str) -> dict[str, int]:
                if not isinstance(raw_option, Mapping):
                    raise ValueError(f"{label} must be an object")
                required_option_keys = {"recipe_spell", "crafted_item", "pattern_item"}
                missing_option = sorted(required_option_keys - set(raw_option))
                if missing_option:
                    raise ValueError(f"{label} missing key(s): {missing_option}")
                option = {key: int(raw_option[key]) for key in required_option_keys}
                if "display_id" in raw_option:
                    option["display_id"] = int(raw_option["display_id"])
                return option

            all_crafted: list[int] = []
            all_patterns: list[int] = []
            all_recipes: list[int] = []
            for tier_name in ("t1", "t2"):
                tier_raw = tiers_raw.get(tier_name)
                if not isinstance(tier_raw, Mapping):
                    raise ValueError(f"mastery.tiers.{tier_name} must be an object")
                required_tier_keys = {
                    "level", "skill", "item_level", "quest_item", "quest", "boss",
                }
                missing = sorted(required_tier_keys - set(tier_raw))
                if missing:
                    raise ValueError(f"mastery.tiers.{tier_name} missing key(s): {missing}")
                tier = {key: int(tier_raw[key]) for key in required_tier_keys}
                primary = parse_tier_option(tier_raw, f"mastery.tiers.{tier_name}")
                raw_alternatives = tier_raw.get("alternatives", [])
                if not isinstance(raw_alternatives, list):
                    raise ValueError(f"mastery.tiers.{tier_name}.alternatives must be a list")
                options = [primary]
                for index, raw_alternative in enumerate(raw_alternatives):
                    options.append(parse_tier_option(
                        raw_alternative,
                        f"mastery.tiers.{tier_name}.alternatives[{index}]",
                    ))
                if len(options) > 4:
                    raise ValueError(
                        f"mastery.tiers.{tier_name} has {len(options)} patterns; "
                        "quest_template supports at most 4 fixed reward items"
                    )
                for key, value in primary.items():
                    tier[key] = value
                tier["options"] = options
                tiers[tier_name] = tier
                for option in options:
                    all_recipes.append(option["recipe_spell"])
                    all_patterns.append(option["pattern_item"])
                    all_crafted.append(option["crafted_item"])
                    self.mastery_recipe_by_id[option["recipe_spell"]] = {
                        "tier": tier_name, **option,
                    }
                self.mastery_quest_item_ids.add(tier["quest_item"])
            if len(set(all_crafted)) != len(all_crafted):
                raise ValueError("mastery crafted item IDs must be distinct")
            if len(set(all_patterns)) != len(all_patterns):
                raise ValueError("mastery pattern item IDs must be distinct")
            if len(set(all_recipes)) != len(all_recipes):
                raise ValueError("mastery recipe spell IDs must be distinct")
            if len(set(all_crafted)) < 2 or len(self.mastery_quest_item_ids) != 2:
                raise ValueError("mastery crafted/quest item IDs must be distinct")
            self.mastery_recipe_ids = set(all_recipes)
            self.mastery_pattern_ids = set(all_patterns)
            self.mastery_crafted_item_ids = set(all_crafted)
            breadcrumb_quest = int(raw_mastery.get("breadcrumb_quest", 0))
            if breadcrumb_quest <= 0:
                raise ValueError("mastery.breadcrumb_quest must be a positive integer")
            self.mastery_quest_ids = {
                breadcrumb_quest, tiers["t1"]["quest"], tiers["t2"]["quest"],
            }
            if len(self.mastery_quest_ids) != 3:
                raise ValueError("mastery quest IDs must be distinct")
            trainers_raw = raw_mastery.get("breadcrumb_trainers")
            if (
                not isinstance(trainers_raw, list)
                or not trainers_raw
                or not all(isinstance(v, int) and v > 0 for v in trainers_raw)
            ):
                raise ValueError("mastery.breadcrumb_trainers must be non-empty positive integers")
            self.mastery_breadcrumb_trainers = sorted(set(int(v) for v in trainers_raw))
            master_raw = raw_mastery.get("master")
            if not isinstance(master_raw, Mapping):
                raise ValueError("mastery.master must be an object")
            required_master_keys = {
                "entry", "guid", "map", "x", "y", "z", "o", "display_id",
                "name_en", "name_es", "title_en", "title_es",
            }
            missing_master = sorted(required_master_keys - set(master_raw))
            if missing_master:
                raise ValueError(f"mastery.master missing key(s): {missing_master}")
            self.mastery = dict(raw_mastery)
            self.mastery_tiers = tiers
            self.recipe_item_ids |= self.mastery_pattern_ids
        item_range = self.ranges.get("item_template", set())
        if not self.recipe_item_ids <= item_range:
            self.fail("recipe_item_range is not contained in item_template range")
        if self.mastery is not None:
            if not self.mastery_recipe_ids <= self.recipe_ids:
                self.fail("mastery recipe_spell IDs are not contained in recipe_spell_range")
            if not (self.mastery_quest_item_ids | self.mastery_crafted_item_ids | self.mastery_pattern_ids) <= item_range:
                self.fail("mastery item IDs are not contained in item_template range")
            if not self.mastery_recipe_ids <= self.ranges.get("spell_dbc", set()):
                self.fail("mastery recipe spells are not contained in spell_dbc range")
        if not self.material_ids <= item_range:
            self.fail("material_ids are not contained in item_template range")
        if self.recipe_item_ids & self.material_ids:
            self.fail("recipe_item_range and material_ids overlap")
        if self.recipe_style == "enchanting":
            if not self.scroll_item_ids <= item_range:
                self.fail("scroll_item_range is not contained in item_template range")
            if self.scroll_item_ids & self.recipe_item_ids:
                self.fail("scroll_item_range and recipe_item_range overlap")
            if self.scroll_item_ids & self.material_ids:
                self.fail("scroll_item_range and material_ids overlap")
            for helper_id in self.auxiliary_spells:
                if helper_id in self.recipe_ids:
                    self.fail(f"auxiliary spell {helper_id} overlaps recipe_spell_range")
            if set(self.auxiliary_spells) & set(self.existing_formula_spells):
                self.fail("auxiliary_spells overlaps existing_formula_spells")
            enchanting_recipe_ids = self.recipe_ids - self.mastery_recipe_ids
            if set(self.enchanting_recipes) != enchanting_recipe_ids:
                self.fail(
                    "enchanting_recipes keys must match recipe_spell_range minus mastery recipes exactly: "
                    f"missing {sorted(enchanting_recipe_ids - set(self.enchanting_recipes))[:8]}, "
                    f"extra {sorted(set(self.enchanting_recipes) - enchanting_recipe_ids)[:8]}"
                )
            if set(self.existing_formula_spells) & self.recipe_ids:
                self.fail("existing_formula_spells overlaps recipe_spell_range")
        if not self.trainer_recipe_ids <= self.recipe_ids:
            self.fail("trainer_recipe_range is not contained in recipe_spell_range")
        vendor_recipe_ids = set(self.vendor_recipes)
        drop_recipe_ids = set(self.recipe_drops)
        allowed_formula_targets = set(self.recipe_ids) | set(
            self.existing_formula_spells
        )
        if vendor_recipe_ids - allowed_formula_targets:
            self.fail("vendor_recipes contains spell IDs outside recipe_spell_range")
        if drop_recipe_ids - allowed_formula_targets:
            self.fail("recipe_drops contains spell IDs outside recipe_spell_range")
        if vendor_recipe_ids & drop_recipe_ids:
            self.fail("vendor_recipes overlaps recipe_drops")
        if (vendor_recipe_ids | drop_recipe_ids) & self.trainer_recipe_ids:
            self.fail("vendor_recipes/recipe_drops overlaps trainer_recipe_range")
        spell_ids = self.ranges.get("spell_dbc")
        if spell_ids is None:
            raise ValueError("spec ranges must include spell_dbc")
        if not self.recipe_ids <= spell_ids:
            self.fail("recipe_spell_range is not contained in spell_dbc range")
        if self.recipe_style == "enchanting":
            for helper_id in self.auxiliary_spells:
                if helper_id not in spell_ids:
                    self.fail(f"auxiliary spell {helper_id} is not in spell_dbc range")
        trainer_ids = spec["trainer_ids"]
        if (
            not isinstance(trainer_ids, list)
            or not trainer_ids
            or not all(isinstance(value, int) and value > 0 for value in trainer_ids)
        ):
            raise ValueError("trainer_ids must be a non-empty list of positive integers")
        self.trainer_ids = sorted(set(trainer_ids))
        if len(self.trainer_ids) != len(trainer_ids):
            self.fail("trainer_ids contains duplicates")
        for trainer_id in self.trainer_required_abilities:
            if trainer_id not in self.trainer_ids:
                self.fail(
                    f"trainer_required_abilities trainer {trainer_id} is not in trainer_ids"
                )
        if self.trainer_recipe_ids_by_trainer:
            if set(self.trainer_recipe_ids_by_trainer) != set(self.trainer_ids):
                self.fail(
                    "trainer_recipe_sets keys must match trainer_ids exactly: "
                    f"{sorted(self.trainer_recipe_ids_by_trainer)} vs {self.trainer_ids}"
                )
        else:
            self.trainer_recipe_ids_by_trainer = {
                trainer_id: set(self.trainer_recipe_ids)
                for trainer_id in self.trainer_ids
            }
        new_sql_rel = spec["sql"].get("new_content")
        if not isinstance(new_sql_rel, str):
            raise ValueError("sql.new_content path is required")
        self.new_sql_path = new_sql_rel
        feature_doc = self.path(spec["feature_doc"])
        if not feature_doc.is_file():
            self.fail(f"missing feature document: {feature_doc}")

    def _check_manifest(self) -> None:
        manifest_rel = self.spec.get("manifest")
        if not manifest_rel:
            return
        path = self.path(manifest_rel)
        if not path.is_file():
            self.fail(f"missing SQL manifest: {path}")
            return
        lines = [
            line.strip()
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        sql_paths = [self.new_sql_path]
        existing = self.spec.get("existing_updates")
        if existing and existing.get("sql"):
            sql_paths.append(existing["sql"])
        positions: list[int] = []
        for relative in sql_paths:
            name = Path(relative).name
            if name not in lines:
                self.fail(f"manifest {manifest_rel} does not list {name}")
            else:
                positions.append(lines.index(name))
        if positions != sorted(positions):
            self.fail(
                "manifest order is wrong: new_content SQL must precede existing-updates SQL"
            )

    # ---------- new content SQL ----------

    def _validate_new_sql(self) -> None:
        path = self.path(self.new_sql_path)
        if not path.is_file():
            self.fail(f"missing new-content SQL file: {path}")
            return
        try:
            sql = parse_sql_file(path)
        except (SQLParseError, OSError) as exc:
            self.fail(f"failed to parse new-content SQL: {exc}")
            return
        self.new_sql = sql
        if not re.search(r"\bSTART\s+TRANSACTION\b", sql.text, re.IGNORECASE):
            self.fail(f"{self.new_sql_path}: missing START TRANSACTION")
        if not re.search(r"\bCOMMIT\b", sql.text, re.IGNORECASE):
            self.fail(f"{self.new_sql_path}: missing COMMIT")

        for insert in sql.inserts:
            if insert.ignore:
                self.fail(
                    f"{self.new_sql_path}:{insert.line}: owned new-content INSERT {insert.table} must not use IGNORE"
                )
            columns = self.table_columns.setdefault(insert.table, insert.columns)
            if columns != insert.columns:
                self.fail(
                    f"{self.new_sql_path}:{insert.line}: inconsistent INSERT columns for {insert.table}"
                )
            self.table_rows.setdefault(insert.table, []).extend(insert.rows)
            # Owned-range idempotency: every inserted row must be removed by an
            # earlier DELETE for the same table.
            uncovered = []
            for row in insert.rows:
                covered = False
                for delete in sql.deletes:
                    if delete.table != insert.table or delete.line >= insert.line:
                        continue
                    try:
                        if condition_matches(
                            delete.where, row, line=delete.line, path=sql.path
                        ):
                            covered = True
                            break
                    except SQLParseError as exc:
                        self.fail(f"invalid DELETE condition: {exc}")
                        covered = True
                        break
                if not covered and len(uncovered) < 3:
                    uncovered.append(row)
            if uncovered:
                self.fail(
                    f"{self.new_sql_path}:{insert.line}: {insert.table} INSERT rows are not covered by an earlier DELETE (examples: {uncovered})"
                )

        expected_tables = (
            set(self.spec["ranges"])
            | {"trainer_spell"}
            | set(self.spec.get("extra_tables", []))
        )
        unexpected = set(self.table_rows) - expected_tables
        for table in sorted(unexpected):
            self.fail(f"unexpected table in new-content SQL: {table}")
        for table in sorted(expected_tables):
            if table not in self.table_rows:
                self.fail(f"new-content SQL is missing INSERT rows for {table}")

        expected_counts = self.spec.get("expected_counts", {})
        for table, expected_count in expected_counts.items():
            actual = len(self.table_rows.get(table, []))
            if actual != expected_count:
                self.fail(
                    f"new-content SQL {table} row count {actual} != expected {expected_count}"
                )

        id_columns = {
            "item_template": "entry",
            "item_template_locale": "ID",
            "item_dbc": "ID",
            "spell_dbc": "ID",
            "skilllineability_dbc": "ID",
            "spellitemenchantment_dbc": "ID",
            "itemlimitcategory_dbc": "ID",
        }
        for table, expected_ids in self.ranges.items():
            rows = self.table_rows.get(table, [])
            id_column = id_columns.get(table)
            if id_column is None:
                self.fail(f"no ID column mapping configured for range table {table}")
                continue
            columns = self.table_columns.get(table, ())
            if id_column not in columns:
                self.fail(f"new-content SQL {table} missing ID column {id_column}")
                continue
            actual_ids = [row[id_column] for row in rows]
            if len(actual_ids) != len(set(actual_ids)):
                self.fail(f"duplicate IDs in new-content SQL {table}")
            actual_set = set(actual_ids)
            missing = expected_ids - actual_set
            extra = actual_set - expected_ids
            if missing:
                self.fail(
                    f"new-content SQL {table} missing {len(missing)} ID(s) from range: {sorted(missing)[:8]}"
                )
            if extra:
                self.fail(
                    f"new-content SQL {table} has ID(s) outside range: {sorted(extra)[:8]}"
                )

        self.items = {row["entry"]: row for row in self.table_rows.get("item_template", [])}
        self.produced_item_ids = (
            set(self.items) - self.recipe_item_ids - self.material_ids - self.mastery_quest_item_ids
        )
        self.item_locales = {
            row["ID"]: row for row in self.table_rows.get("item_template_locale", [])
        }
        for locale_row in self.table_rows.get("item_template_locale", []):
            if locale_row.get("locale") != "esES":
                self.fail(
                    f"item_template_locale {locale_row.get('ID')}: expected locale esES, got {locale_row.get('locale')!r}"
                )
            if not isinstance(locale_row.get("Name"), str) or not locale_row["Name"].strip():
                self.fail(
                    f"item_template_locale {locale_row.get('ID')}: empty esES Name"
                )
        self.spells = {row["ID"]: row for row in self.table_rows.get("spell_dbc", [])}

    # ---------- item and disenchant checks ----------

    def _validate_new_items(self) -> None:
        item_column_sets = {
            table: set(self.table_columns.get(table, ()))
            for table in ("item_template", "item_dbc")
        }
        required_item_fields = {
            "entry",
            "class",
            "subclass",
            "SoundOverrideSubclass",
            "Material",
            "displayid",
            "InventoryType",
            "sheath",
            "Quality",
            "ItemLevel",
            "DisenchantID",
            "RequiredDisenchantSkill",
            "name",
        }
        for field in sorted(required_item_fields - item_column_sets["item_template"]):
            self.fail(f"item_template INSERT is missing required column {field}")
        item_dbc_rows = {
            row["ID"]: row for row in self.table_rows.get("item_dbc", [])
        }
        if set(self.items) != set(item_dbc_rows):
            self.fail("item_template IDs and SQL item_dbc IDs are not identical")
        for item_id, item_row in sorted(self.items.items()):
            if item_id not in self.item_locales:
                self.fail(f"item {item_id}: missing item_template_locale esES row")
            dbc_row = item_dbc_rows.get(item_id)
            if dbc_row is None:
                continue
            mappings = [
                ("class", "ClassID"),
                ("subclass", "SubclassID"),
                ("SoundOverrideSubclass", "Sound_Override_Subclassid"),
                ("Material", "Material"),
                ("displayid", "DisplayInfoID"),
                ("InventoryType", "InventoryType"),
                ("sheath", "SheatheType"),
            ]
            for item_col, dbc_col in mappings:
                if (item_row.get(item_col) & 0xFFFFFFFF) != (
                    dbc_row.get(dbc_col) & 0xFFFFFFFF
                ):
                    self.fail(
                        f"item {item_id}: item_template.{item_col}={item_row.get(item_col)!r} "
                        f"does not match item_dbc.{dbc_col}={dbc_row.get(dbc_col)!r}"
                    )
            if self.spec.get("check_disenchant_tiers"):
                quality = item_row.get("Quality")
                actual_pair = (
                    item_row.get("DisenchantID"),
                    item_row.get("RequiredDisenchantSkill"),
                )
                if item_id in self.recipe_item_ids or item_id in self.material_ids:
                    if actual_pair != (0, -1):
                        self.fail(
                            f"item {item_id}: non-equipment/design item must not be disenchantable, got {actual_pair}"
                        )
                elif not isinstance(quality, int) or quality not in (1, 2, 3, 4):
                    self.fail(
                        f"item {item_id}: unsupported Quality {quality!r} for disenchant tier check"
                    )
                else:
                    expected_pair = expected_disenchant(
                        quality,
                        int(item_row.get("ItemLevel", 0)),
                        int(item_row.get("class", 0)),
                        int(item_row.get("subclass", 0)),
                    )
                    if actual_pair != expected_pair:
                        self.fail(
                            f"item {item_id}: DisenchantID/RequiredDisenchantSkill {actual_pair} != expected {expected_pair} for quality={quality} ilvl={item_row.get('ItemLevel')}"
                        )

        self._validate_new_item_constraints()

    def _validate_new_item_constraints(self) -> None:
        unique_ids = {int(value) for value in self.spec.get("unique_equipped_item_ids", [])}
        for item_id in sorted(unique_ids):
            item = self.items.get(item_id)
            if item is None:
                self.fail(f"unique_equipped_item_ids references missing item {item_id}")
                continue
            if not (int(item.get("Flags", 0)) & 0x80000):
                self.fail(f"item {item_id}: expected ITEM_FLAG_UNIQUE_EQUIPPABLE (0x80000)")
        skill_required = self.spec.get("skill_required_item_ids", {})
        if isinstance(skill_required, Mapping):
            for key, rank in skill_required.items():
                item_id = int(key)
                item = self.items.get(item_id)
                if item is None:
                    self.fail(f"skill_required_item_ids references missing item {item_id}")
                    continue
                if item.get("RequiredSkill") != self.spec["skill_line_id"]:
                    self.fail(
                        f"item {item_id}: RequiredSkill={item.get('RequiredSkill')!r}, expected {self.spec['skill_line_id']}"
                    )
                if item.get("RequiredSkillRank") != int(rank):
                    self.fail(
                        f"item {item_id}: RequiredSkillRank={item.get('RequiredSkillRank')!r}, expected {rank}"
                    )
                if item.get("bonding") != 1:
                    self.fail(f"item {item_id}: expected bind-on-pickup (bonding=1)")
        if self.spec.get("require_boe_crafted_equipment"):
            for item_id in sorted(self.produced_item_ids):
                item = self.items.get(item_id)
                if item is None or item.get("class") not in (2, 4):
                    continue
                if item_id in self.mastery_crafted_item_ids:
                    continue
                if item.get("bonding") != 2:
                    self.fail(
                        f"item {item_id}: crafted equipment bonding={item.get('bonding')!r}, expected 2 (bind on equip)"
                    )
                if item.get("RequiredSkill") not in (0, None) or item.get(
                    "RequiredSkillRank"
                ) not in (0, None):
                    self.fail(
                        f"item {item_id}: crafted equipment requires skill "
                        f"{item.get('RequiredSkill')!r}/{item.get('RequiredSkillRank')!r}, expected 0/0"
                    )
        limit_categories = self.spec.get("limit_category_items", {})
        if isinstance(limit_categories, Mapping):
            category_ids = {
                int(value) for value in limit_categories.values()
            }
            allowed_categories = self.ranges.get("itemlimitcategory_dbc", set())
            for item_id_text, category_id in limit_categories.items():
                item_id = int(item_id_text)
                item = self.items.get(item_id)
                if item is None:
                    self.fail(f"limit_category_items references missing item {item_id}")
                    continue
                if item.get("ItemLimitCategory") != int(category_id):
                    self.fail(
                        f"item {item_id}: ItemLimitCategory={item.get('ItemLimitCategory')!r}, expected {category_id}"
                    )
                if int(category_id) not in allowed_categories:
                    self.fail(
                        f"item {item_id}: ItemLimitCategory {category_id} is not in itemlimitcategory range"
                    )
        containers = self.spec.get("container_items", {})
        if isinstance(containers, Mapping):
            for item_id_text, raw_config in sorted(containers.items()):
                item_id = int(item_id_text)
                item = self.items.get(item_id)
                if item is None:
                    self.fail(f"container_items references missing item {item_id}")
                    continue
                if not isinstance(raw_config, Mapping):
                    self.fail(f"container_items item {item_id}: config must be an object")
                    continue
                expected_fields = {
                    "subclass": "subclass",
                    "slots": "ContainerSlots",
                    "bag_family": "BagFamily",
                    "bonding": "bonding",
                }
                if item.get("class") != 1:
                    self.fail(f"container item {item_id}: expected class 1, got {item.get('class')!r}")
                if item.get("InventoryType") != 18:
                    self.fail(
                        f"container item {item_id}: expected InventoryType=18, got {item.get('InventoryType')!r}"
                    )
                for config_key, item_column in expected_fields.items():
                    if config_key not in raw_config:
                        if config_key == "bonding":
                            expected = 2
                        else:
                            self.fail(
                                f"container_items item {item_id}: missing {config_key!r}"
                            )
                            continue
                    else:
                        expected = int(raw_config[config_key])
                    if item.get(item_column) != expected:
                        self.fail(
                            f"container item {item_id}: {item_column}={item.get(item_column)!r}, expected {expected}"
                        )
        drop_recipe_item_ids = {
            int(config["recipe_item"])
            for config in self.recipe_drops.values()
        }
        for recipe_item_id in sorted(self.recipe_item_ids):
            row = self.items.get(recipe_item_id)
            if row is None:
                continue
            if row.get("class") != 9 or row.get("subclass") != self.recipe_item_subclass:
                self.fail(
                    f"recipe item {recipe_item_id}: expected class 9 subclass {self.recipe_item_subclass}"
                )
            flags = int(row.get("Flags", 0))
            if flags & 0x02000000:
                self.fail(
                    f"recipe item {recipe_item_id}: Flags={row.get('Flags')!r} hides the recipe from players without the profession"
                )
            elif flags != 64:
                self.fail(
                    f"recipe item {recipe_item_id}: Flags={row.get('Flags')!r}, expected 64 (visible PLAYERCAST recipe item)"
                )
            for slot in range(2, 6):
                charges = row.get(f"spellcharges_{slot}", 0)
                if charges != 0:
                    self.fail(
                        f"recipe item {recipe_item_id}: spellcharges_{slot}={charges!r}, expected 0"
                    )
            if recipe_item_id in drop_recipe_item_ids:
                expected_binding = 0
                override = self.recipe_item_binding_overrides.get(recipe_item_id)
                if override is not None and override != 0:
                    self.fail(
                        f"recipe item {recipe_item_id}: boss-drop recipe must override binding to 0, got {override}"
                    )
            else:
                expected_binding = self.recipe_item_binding_overrides.get(recipe_item_id, 1)
            if row.get("bonding") != expected_binding:
                self.fail(
                    f"recipe item {recipe_item_id}: expected bonding={expected_binding}, got {row.get('bonding')!r}"
                )
            if row.get("RequiredSkill") != self.spec["skill_line_id"]:
                self.fail(
                    f"recipe item {recipe_item_id}: RequiredSkill={row.get('RequiredSkill')!r}, expected {self.spec['skill_line_id']}"
                )
            use_spell = self.spec.get("recipe_item_use_spell")
            if use_spell is not None and row.get("spellid_1") != int(use_spell):
                self.fail(
                    f"recipe item {recipe_item_id}: spellid_1={row.get('spellid_1')!r}, expected {use_spell}"
                )
            if row.get("spelltrigger_1") != 0:
                self.fail(f"recipe item {recipe_item_id}: spelltrigger_1 must be 0")
            linked_spell = row.get("spellid_2")
            if linked_spell not in self.recipe_ids and linked_spell not in self.existing_formula_spells:
                self.fail(
                    f"recipe item {recipe_item_id}: spellid_2={linked_spell!r} is not a recipe spell"
                )
            trigger = self.spec.get("recipe_item_learn_trigger", 6)
            if row.get("spelltrigger_2") != int(trigger):
                self.fail(
                    f"recipe item {recipe_item_id}: spelltrigger_2={row.get('spelltrigger_2')!r}, expected {trigger}"
                )
        for material_id in sorted(self.material_ids):
            row = self.items.get(material_id)
            if row is None:
                self.fail(f"material_ids references missing item {material_id}")

    # ---------- recipes, materials and trainers ----------

    def _validate_recipes_and_trainers(self) -> None:
        recipe_items: list[int] = []
        for recipe_id in sorted(self.recipe_ids):
            row = self.spells.get(recipe_id)
            if row is None:
                self.fail(f"recipe spell {recipe_id}: missing spell_dbc row")
                continue
            expected_effect = 24 if recipe_id in self.mastery_recipe_ids else int(self.spec.get("recipe_effect", 24))
            if row.get("Effect_1") != expected_effect:
                self.fail(
                    f"recipe spell {recipe_id}: Effect_1={row.get('Effect_1')!r}, expected recipe effect {expected_effect}"
                )
            if self.recipe_style == "enchanting" and recipe_id not in self.mastery_recipe_ids:
                self._validate_recipe_reagents(recipe_id, row)
                continue
            item_id = row.get("EffectItemType_1")
            if item_id not in self.produced_item_ids:
                self.fail(
                    f"recipe spell {recipe_id}: EffectItemType_1={item_id!r} is not a produced new item"
                )
            else:
                recipe_items.append(item_id)
                item = self.items[item_id]
                if self.spec.get("item_name_matches_recipe", True):
                    if item.get("name") != row.get("Name_Lang_enUS"):
                        self.fail(
                            f"recipe spell {recipe_id}: enUS name {row.get('Name_Lang_enUS')!r} != item name {item.get('name')!r}"
                        )
                if self.spec.get("item_locale_matches_recipe_name", True):
                    locale_row = self.item_locales.get(item_id)
                    if locale_row is not None and locale_row.get("Name") != row.get(
                        "Name_Lang_esES"
                    ):
                        self.fail(
                            f"recipe spell {recipe_id}: esES name {row.get('Name_Lang_esES')!r} != item locale name {locale_row.get('Name')!r}"
                        )
            self._validate_recipe_reagents(recipe_id, row)

        if self.spec.get("recipe_item_one_to_one", True):
            if len(recipe_items) != len(set(recipe_items)):
                self.fail("multiple recipe spells create the same item")
            if set(recipe_items) != set(self.produced_item_ids):
                missing = sorted(set(self.produced_item_ids) - set(recipe_items))
                self.fail(
                    f"new crafted items not produced by any recipe: {missing[:8]}"
                )

        # Recipe drops must remain visible to all players: no loot conditions
        # and no profession/specialization condition configuration.
        condition_rows = self.table_rows.get("conditions", [])
        for recipe_id, config in sorted(self.recipe_drops.items()):
            item_id = int(config["recipe_item"])
            entries = [int(entry) for entry in config.get("entries", [])]
            chance = float(config.get("chance", 100))
            if not 30 <= chance <= 50:
                self.fail(
                    f"recipe_drops {recipe_id}: chance {chance:g} is outside the "
                    "project 30-50% boss recipe drop band"
                )
            for forbidden_key in ("required_skill", "required_spell"):
                if forbidden_key in config:
                    self.fail(
                        f"recipe_drops {recipe_id}: {forbidden_key} is not allowed; "
                        "recipe drops must remain visible to all players without loot conditions"
                    )
            for entry in entries:
                if any(
                    row.get("SourceTypeOrReferenceId") == 1
                    and row.get("SourceGroup") == entry
                    and row.get("SourceEntry") == item_id
                    for row in condition_rows
                ):
                    self.fail(
                        f"recipe drop ({entry}, {item_id}) must not be gated by conditions; recipe drops must remain visible to all players"
                    )

        # Recipe items must map one-to-one to vendor recipes; trainer recipes
        # must not use design items.
        recipe_item_by_spell: dict[int, int] = {}
        for recipe_item_id in sorted(self.recipe_item_ids):
            row = self.items.get(recipe_item_id)
            if row is None:
                continue
            linked = row.get("spellid_2")
            if linked in recipe_item_by_spell:
                self.fail(
                    f"multiple recipe items teach recipe spell {linked}: {recipe_item_by_spell[linked]} and {recipe_item_id}"
                )
            recipe_item_by_spell[linked] = recipe_item_id
        for recipe_id in sorted(set(self.recipe_ids) | set(self.existing_formula_spells)):
            recipe_item_id = recipe_item_by_spell.get(recipe_id)
            vendor_config = self.vendor_recipes.get(recipe_id)
            drop_config = self.recipe_drops.get(recipe_id)
            if recipe_id in self.mastery_recipe_ids:
                expected_item = self.mastery_recipe_by_id[recipe_id]["pattern_item"]
                if vendor_config is not None or drop_config is not None:
                    self.fail(
                        f"mastery recipe {recipe_id} must not have vendor_recipes or recipe_drops entry"
                    )
                if recipe_item_id != expected_item:
                    self.fail(
                        f"mastery recipe {recipe_id}: recipe pattern item {recipe_item_id!r} != expected {expected_item}"
                    )
                continue
            if recipe_id in self.trainer_recipe_ids:
                if vendor_config is not None:
                    self.fail(f"trainer recipe {recipe_id} must not have vendor_recipes entry")
                if drop_config is not None:
                    self.fail(f"trainer recipe {recipe_id} must not have recipe_drops entry")
                if recipe_item_id is not None:
                    self.fail(
                        f"trainer recipe {recipe_id} must not have a design recipe item ({recipe_item_id})"
                    )
            else:
                if (vendor_config is None) == (drop_config is None):
                    self.fail(
                        f"non-trainer recipe {recipe_id} must have exactly one of vendor_recipes or recipe_drops"
                    )
                if recipe_item_id is None:
                    self.fail(
                        f"non-trainer recipe {recipe_id} has no design recipe item"
                    )
                if recipe_item_id is not None and vendor_config is not None:
                    expected_item = vendor_config.get("recipe_item")
                    if recipe_item_id != expected_item:
                        self.fail(
                            f"recipe {recipe_id}: design item {recipe_item_id} != expected {expected_item}"
                        )
                    row = self.items[recipe_item_id]
                    if row.get("RequiredReputationFaction") != vendor_config.get(
                        "required_reputation_faction"
                    ):
                        self.fail(
                            f"recipe item {recipe_item_id}: RequiredReputationFaction={row.get('RequiredReputationFaction')!r}, expected {vendor_config.get('required_reputation_faction')!r}"
                        )
                    if row.get("RequiredReputationRank") != vendor_config.get(
                        "required_reputation_rank"
                    ):
                        self.fail(
                            f"recipe item {recipe_item_id}: RequiredReputationRank={row.get('RequiredReputationRank')!r}, expected {vendor_config.get('required_reputation_rank')!r}"
                        )
                    if row.get("BuyPrice") != vendor_config.get("buy_price"):
                        self.fail(
                            f"recipe item {recipe_item_id}: BuyPrice={row.get('BuyPrice')!r}, expected {vendor_config.get('buy_price')!r}"
                        )
                if recipe_item_id is not None and drop_config is not None:
                    expected_item = drop_config.get("recipe_item")
                    if recipe_item_id != expected_item:
                        self.fail(
                            f"recipe {recipe_id}: design item {recipe_item_id} != expected {expected_item}"
                        )
                    row = self.items[recipe_item_id]
                    if row.get("RequiredReputationFaction") != 0:
                        self.fail(
                            f"dropped recipe item {recipe_item_id}: RequiredReputationFaction={row.get('RequiredReputationFaction')!r}, expected 0"
                        )
                    if row.get("RequiredReputationRank") != 0:
                        self.fail(
                            f"dropped recipe item {recipe_item_id}: RequiredReputationRank={row.get('RequiredReputationRank')!r}, expected 0"
                        )
                    if row.get("BuyPrice") != 0:
                        self.fail(
                            f"dropped recipe item {recipe_item_id}: BuyPrice={row.get('BuyPrice')!r}, expected 0"
                        )
                    if not drop_config.get("entries"):
                        self.fail(
                            f"recipe_drops {recipe_id}: entries must not be empty"
                        )
        for recipe_id in sorted(
            (set(self.vendor_recipes) | set(self.recipe_drops))
            - set(recipe_item_by_spell)
        ):
            self.fail(
                f"vendor_recipes/recipe_drops references recipe {recipe_id} without a design item"
            )
        if self.recipe_style == "enchanting":
            for spell_id, rank in sorted(self.existing_formula_spells.items()):
                recipe_item_id = recipe_item_by_spell.get(spell_id)
                if recipe_item_id is None:
                    self.fail(
                        f"existing formula spell {spell_id} has no formula item in recipe_item_range"
                    )
                    continue
                row = self.items.get(recipe_item_id)
                if row is not None and row.get("RequiredSkillRank") != int(rank):
                    self.fail(
                        f"existing formula item {recipe_item_id}: RequiredSkillRank="
                        f"{row.get('RequiredSkillRank')!r}, expected {rank}"
                    )
                vendor_config = self.vendor_recipes.get(spell_id)
                drop_config = self.recipe_drops.get(spell_id)
                if (vendor_config is None) == (drop_config is None):
                    self.fail(
                        f"existing formula spell {spell_id} must have exactly one of "
                        "vendor_recipes or recipe_drops"
                    )

        # Vendor rows must be the exact design-item x vendor cartesian product.
        expected_vendor_rows: set[tuple[int, int]] = set()
        for recipe_id, config in sorted(self.vendor_recipes.items()):
            item_id = int(config["recipe_item"])
            for vendor_id in config.get("vendors", []):
                expected_vendor_rows.add((int(vendor_id), item_id))
        vendor_rows = self.table_rows.get("npc_vendor", [])
        actual_vendor_rows = [
            (row.get("entry"), row.get("item")) for row in vendor_rows
        ]
        if len(actual_vendor_rows) != len(set(actual_vendor_rows)):
            self.fail("duplicate (entry, item) rows in npc_vendor")
        actual_vendor_set = set(actual_vendor_rows)
        missing_vendor = expected_vendor_rows - actual_vendor_set
        extra_vendor = actual_vendor_set - expected_vendor_rows
        if missing_vendor:
            self.fail(
                f"npc_vendor missing {len(missing_vendor)} expected row(s): {sorted(missing_vendor)[:6]}"
            )
        if extra_vendor:
            self.fail(
                f"npc_vendor has {len(extra_vendor)} unexpected row(s): {sorted(extra_vendor)[:6]}"
            )

        # Loot drops (generic material drops and recipe design drops) must
        # match the spec entries exactly.
        expected_loot = list(self.spec.get("loot_drops", []))
        for recipe_id, config in sorted(self.recipe_drops.items()):
            item_id = int(config["recipe_item"])
            for entry in config.get("entries", []):
                expected_loot.append(
                    {
                        "entry": int(entry),
                        "item": item_id,
                        "chance": config.get("chance", 100),
                        "min_count": config.get("min_count", 1),
                        "max_count": config.get("max_count", 1),
                    }
                )
        loot_rows = self.table_rows.get("creature_loot_template", [])
        if expected_loot or loot_rows:
            if len(loot_rows) != len(expected_loot):
                self.fail(
                    f"creature_loot_template row count {len(loot_rows)} != expected {len(expected_loot)}"
                )
            for config in expected_loot:
                matched = [
                    row
                    for row in loot_rows
                    if row.get("Entry") == int(config["entry"])
                    and row.get("Item") == int(config["item"])
                ]
                if not matched:
                    self.fail(
                        f"creature_loot_template missing drop ({config['entry']}, {config['item']})"
                    )
                    continue
                row = matched[0]
                if float(row.get("Chance", 0)) != float(config.get("chance", 100)):
                    self.fail(
                        f"creature_loot_template ({config['entry']}, {config['item']}): Chance={row.get('Chance')!r}, expected {config.get('chance')!r}"
                    )
                if row.get("MinCount") != int(config.get("min_count", 1)):
                    self.fail(
                        f"creature_loot_template ({config['entry']}, {config['item']}): MinCount={row.get('MinCount')!r}"
                    )
                if row.get("MaxCount") != int(config.get("max_count", 1)):
                    self.fail(
                        f"creature_loot_template ({config['entry']}, {config['item']}): MaxCount={row.get('MaxCount')!r}"
                    )
                if row.get("Reference") != 0:
                    self.fail(
                        f"creature_loot_template ({config['entry']}, {config['item']}): Reference={row.get('Reference')!r}, expected 0"
                    )
                if row.get("QuestRequired") != 0:
                    self.fail(
                        f"creature_loot_template ({config['entry']}, {config['item']}): QuestRequired={row.get('QuestRequired')!r}, expected 0"
                    )
                if row.get("LootMode") != 1:
                    self.fail(
                        f"creature_loot_template ({config['entry']}, {config['item']}): LootMode={row.get('LootMode')!r}, expected 1"
                    )

        # Trainer rows must be the exact trainer-recipe x trainer cartesian product.
        trainer_rows = self.table_rows.get("trainer_spell", [])
        expected_keys = {
            (trainer_id, recipe_id)
            for trainer_id, recipe_ids in self.trainer_recipe_ids_by_trainer.items()
            for recipe_id in recipe_ids
        }
        keys = [(row.get("TrainerId"), row.get("SpellId")) for row in trainer_rows]
        if len(keys) != len(set(keys)):
            self.fail("duplicate (TrainerId, SpellId) rows in trainer_spell")
        actual_keys = set(keys)
        missing = expected_keys - actual_keys
        extra = actual_keys - expected_keys
        if missing:
            self.fail(
                f"trainer_spell missing {len(missing)} expected row(s): {sorted(missing)[:6]}"
            )
        if extra:
            self.fail(
                f"trainer_spell has {len(extra)} unexpected row(s): {sorted(extra)[:6]}"
            )
        slug_by_spell = {
            row.get("Spell"): row.get("MinSkillLineRank")
            for row in self.table_rows.get("skilllineability_dbc", [])
        }
        for trainer_id, recipe_id in keys:
            row = next(
                (
                    candidate
                    for candidate in trainer_rows
                    if candidate.get("TrainerId") == trainer_id
                    and candidate.get("SpellId") == recipe_id
                ),
                None,
            )
            if row is None:
                continue
            if row.get("ReqSkillLine") != self.spec["skill_line_id"]:
                self.fail(
                    f"trainer_spell ({trainer_id}, {recipe_id}): ReqSkillLine={row.get('ReqSkillLine')!r}, expected {self.spec['skill_line_id']}"
                )
            if not isinstance(row.get("MoneyCost"), int) or row["MoneyCost"] <= 0:
                self.fail(
                    f"trainer_spell ({trainer_id}, {recipe_id}): MoneyCost must be positive, got {row.get('MoneyCost')!r}"
                )
            expected_ability = self.trainer_required_abilities.get(trainer_id, 0)
            if row.get("ReqAbility1", 0) != expected_ability:
                self.fail(
                    f"trainer_spell ({trainer_id}, {recipe_id}): ReqAbility1={row.get('ReqAbility1', 0)!r}, expected {expected_ability}"
                )
            if row.get("ReqAbility2", 0) or row.get("ReqAbility3", 0):
                self.fail(
                    f"trainer_spell ({trainer_id}, {recipe_id}): expected ReqAbility2/3 to be 0"
                )
            required_rank = slug_by_spell.get(recipe_id)
            if required_rank is not None and row.get("ReqSkillRank") != required_rank:
                self.fail(
                    f"trainer_spell ({trainer_id}, {recipe_id}): ReqSkillRank={row.get('ReqSkillRank')!r} != SLA MinSkillLineRank={required_rank!r}"
                )

    def _validate_recipe_reagents(
        self, recipe_id: int, row: Mapping[str, Any]
    ) -> None:
        reagents: list[tuple[int, int]] = []
        seen_zero = False
        for index in range(1, 9):
            reagent = row.get(f"Reagent_{index}")
            count = row.get(f"ReagentCount_{index}")
            if not isinstance(reagent, int) or not isinstance(count, int):
                self.fail(
                    f"recipe spell {recipe_id}: Reagent_{index}/ReagentCount_{index} must be integers"
                )
                continue
            if reagent == 0:
                if count != 0:
                    self.fail(
                        f"recipe spell {recipe_id}: Reagent_{index}=0 but ReagentCount_{index}={count}"
                    )
                seen_zero = True
                continue
            if seen_zero:
                self.fail(
                    f"recipe spell {recipe_id}: Reagent_{index}={reagent} follows an empty slot"
                )
            if reagent <= 0:
                self.fail(
                    f"recipe spell {recipe_id}: invalid Reagent_{index}={reagent}"
                )
            if count <= 0:
                self.fail(
                    f"recipe spell {recipe_id}: Reagent_{index}={reagent} has non-positive count {count}"
                )
            reagents.append((reagent, count))
        if not reagents:
            self.fail(f"recipe spell {recipe_id}: no reagents configured")
        reagent_ids = [reagent for reagent, _ in reagents]
        if len(reagent_ids) != len(set(reagent_ids)):
            self.fail(f"recipe spell {recipe_id}: duplicate reagent IDs {reagent_ids}")

    # ---------- skilllineability ----------

    def _validate_skilllineability(self) -> None:
        rows = self.table_rows.get("skilllineability_dbc", [])
        if not rows:
            return
        seen_spells: set[int] = set()
        for row in rows:
            sla_id = row.get("ID")
            spell_id = row.get("Spell")
            if row.get("SkillLine") != self.spec["skill_line_id"]:
                self.fail(
                    f"skilllineability_dbc {sla_id}: SkillLine={row.get('SkillLine')!r}, expected {self.spec['skill_line_id']}"
                )
            if spell_id not in self.recipe_ids:
                self.fail(
                    f"skilllineability_dbc {sla_id}: Spell={spell_id!r} is not a recipe spell"
                )
            if spell_id in seen_spells:
                self.fail(
                    f"skilllineability_dbc {sla_id}: duplicate SLA for recipe spell {spell_id}"
                )
            seen_spells.add(spell_id)
            for field in ("MinSkillLineRank", "TrivialSkillLineRankLow", "TrivialSkillLineRankHigh"):
                if not isinstance(row.get(field), int):
                    self.fail(f"skilllineability_dbc {sla_id}: {field} must be an integer")
            if (
                isinstance(row.get("MinSkillLineRank"), int)
                and row["MinSkillLineRank"] <= 0
            ):
                self.fail(
                    f"skilllineability_dbc {sla_id}: MinSkillLineRank must be positive"
                )
            low = row.get("TrivialSkillLineRankLow")
            high = row.get("TrivialSkillLineRankHigh")
            if isinstance(low, int) and isinstance(high, int) and high <= low:
                self.fail(
                    f"skilllineability_dbc {sla_id}: TrivialSkillLineRankHigh={high} must exceed Low={low}"
                )
            if (
                self.classic_skill_cap is not None
                and isinstance(high, int)
                and high > self.classic_skill_cap
            ):
                self.fail(
                    f"skilllineability_dbc {sla_id}: TrivialSkillLineRankHigh={high} exceeds classic skill cap {self.classic_skill_cap}"
                )
            if (
                self.classic_skill_thresholds is not None
                and isinstance(low, int)
                and isinstance(high, int)
                and isinstance(row.get("MinSkillLineRank"), int)
            ):
                low_offset, high_offset = self.classic_skill_thresholds
                minimum = row["MinSkillLineRank"]
                expected_high = min(minimum + high_offset, self.classic_skill_cap)
                expected_low = min(minimum + low_offset, expected_high - 1)
                if high != expected_high or low != expected_low:
                    self.fail(
                        f"skilllineability_dbc {sla_id}: expected thresholds "
                        f"Low={expected_low}/High={expected_high} for MinSkillLineRank={minimum} "
                        f"with classic_skill_thresholds={list(self.classic_skill_thresholds)}, "
                        f"got Low={low}/High={high}"
                    )
            self.slas_by_spell[spell_id] = row
        missing = self.recipe_ids - seen_spells
        if missing:
            self.fail(
                f"skilllineability_dbc missing SLA rows for recipe spell(s): {sorted(missing)[:8]}"
            )
        recipe_item_by_spell = {}
        for recipe_item_id in sorted(self.recipe_item_ids):
            row = self.items.get(recipe_item_id)
            if row is not None and isinstance(row.get("spellid_2"), int):
                recipe_item_by_spell[row["spellid_2"]] = recipe_item_id
        for spell_id, recipe_item_id in recipe_item_by_spell.items():
            sla = self.slas_by_spell.get(spell_id)
            row = self.items.get(recipe_item_id)
            if sla is None or row is None:
                continue
            if row.get("RequiredSkillRank") != sla.get("MinSkillLineRank"):
                self.fail(
                    f"recipe item {recipe_item_id}: RequiredSkillRank={row.get('RequiredSkillRank')!r} != SLA MinSkillLineRank={sla.get('MinSkillLineRank')!r}"
                )

    # ---------- enchantments / item-use spell references ----------

    def _validate_enchantments(self) -> None:
        enchant_ids = self.ranges.get("spellitemenchantment_dbc")
        use_spells: dict[int, list[int]] = {}
        effect_ids: set[int] = set()
        for spell_id, row in sorted(self.spells.items()):
            if row.get("Effect_1") in (53, 54):
                effect_ids.add(spell_id)
                enchant_id = row.get("EffectMiscValue_1")
                if enchant_ids is None:
                    self.fail(
                        f"spell {spell_id}: enchantment effect present but no spellitemenchantment_dbc range configured"
                    )
                elif enchant_id not in enchant_ids:
                    self.fail(
                        f"spell {spell_id}: EffectMiscValue_1={enchant_id!r} is not in spellitemenchantment range"
                    )
                else:
                    use_spells.setdefault(enchant_id, []).append(spell_id)
        if enchant_ids is None:
            if self.spec.get("permanent_enhancements"):
                self.fail(
                    "permanent_enhancements requires a spellitemenchantment_dbc range"
                )
            if self.spec.get("scope_enchantments"):
                self.fail(
                    "scope_enchantments requires a spellitemenchantment_dbc range"
                )
            return
        clone_enchant_ids = {
            int(config["enchantment"])
            for config in self.existing_enchantment_clones.values()
            if isinstance(config, Mapping) and "enchantment" in config
        }
        missing = enchant_ids - set(use_spells) - clone_enchant_ids
        if missing:
            self.fail(
                f"unreferenced new spellitemenchantment ID(s): {sorted(missing)[:8]}"
            )
        # Item use spell references must exist for new items.
        referenced_use_spells: set[int] = set()
        for item_id, item in sorted(self.items.items()):
            use_spell_id = item.get("spellid_1")
            if use_spell_id in effect_ids:
                referenced_use_spells.add(use_spell_id)
        missing_use = effect_ids - referenced_use_spells
        if missing_use:
            self.fail(
                f"enchantment use spell(s) not referenced by any new item: {sorted(missing_use)[:8]}"
            )
        for item_id, item in sorted(self.items.items()):
            for slot in range(1, 6):
                field = f"spellid_{slot}"
                spell_id = item.get(field)
                if isinstance(spell_id, int) and spell_id != 0:
                    if spell_id in self.spells:
                        # New spell references are covered above for effects 53/54.
                        if self.spells[spell_id].get("Effect_1") in (53, 54):
                            if self.spells[spell_id].get("EffectMiscValue_1") not in enchant_ids:
                                self.fail(
                                    f"item {item_id}: {field}={spell_id} references an invalid enchantment"
                                )
                    # Base-game spells are allowed and not cross-checked here.

        scope = self.spec.get("scope_enchantments", {})
        if isinstance(scope, Mapping):
            enchant_rows = {
                row.get("ID"): row
                for row in self.table_rows.get("spellitemenchantment_dbc", [])
            }
            for item_id_text, raw_config in sorted(scope.items()):
                item_id = int(item_id_text)
                item = self.items.get(item_id)
                if item is None:
                    self.fail(f"scope_enchantments references missing item {item_id}")
                    continue
                if not isinstance(raw_config, Mapping):
                    self.fail(
                        f"scope_enchantments item {item_id}: config must be an object"
                    )
                    continue
                required_keys = {
                    "use_spell", "enchantment", "stat", "value",
                    "required_level", "equipped_item_class",
                    "equipped_item_subclass", "flags",
                }
                missing_keys = sorted(required_keys - set(raw_config))
                if missing_keys:
                    self.fail(
                        f"scope_enchantments item {item_id}: missing key(s) {missing_keys}"
                    )
                    continue
                use_spell_id = int(raw_config["use_spell"])
                enchant_id = int(raw_config["enchantment"])
                stat = int(raw_config["stat"])
                value = int(raw_config["value"])
                required_level = int(raw_config["required_level"])
                equipped_class = int(raw_config["equipped_item_class"])
                equipped_subclass = int(raw_config["equipped_item_subclass"])
                flags = int(raw_config["flags"])
                if item.get("class") != 7 or item.get("subclass") != 3:
                    self.fail(
                        f"scope item {item_id}: expected class 7 subclass 3, got "
                        f"{item.get('class')!r}/{item.get('subclass')!r}"
                    )
                if item.get("bonding") != 0:
                    self.fail(
                        f"scope item {item_id}: expected binding=0, got {item.get('bonding')!r}"
                    )
                if item.get("RequiredLevel") != required_level:
                    self.fail(
                        f"scope item {item_id}: RequiredLevel={item.get('RequiredLevel')!r}, "
                        f"expected {required_level}"
                    )
                if item.get("spellid_1") != use_spell_id or item.get("spelltrigger_1") != 0:
                    self.fail(
                        f"scope item {item_id}: spellid_1/spelltrigger_1 must be "
                        f"{use_spell_id}/0, got {item.get('spellid_1')!r}/{item.get('spelltrigger_1')!r}"
                    )
                use_row = self.spells.get(use_spell_id)
                if use_row is None:
                    self.fail(f"scope item {item_id}: missing use spell {use_spell_id}")
                else:
                    expected_spell_fields = {
                        "Effect_1": 53,
                        "Effect_2": 0,
                        "Effect_3": 0,
                        "EffectMiscValue_1": enchant_id,
                        "EquippedItemClass": equipped_class,
                        "EquippedItemSubclass": equipped_subclass,
                        "EquippedItemInvTypes": 0,
                    }
                    for column, expected in expected_spell_fields.items():
                        if use_row.get(column) != expected:
                            self.fail(
                                f"scope use spell {use_spell_id} ({item_id}): "
                                f"{column}={use_row.get(column)!r}, expected {expected}"
                            )
                enchant_row = enchant_rows.get(enchant_id)
                if enchant_row is None:
                    self.fail(
                        f"scope item {item_id}: missing spellitemenchantment_dbc {enchant_id}"
                    )
                    continue
                expected_enchant_fields = {
                    "Effect_1": 5, "Effect_2": 0, "Effect_3": 0,
                    "EffectArg_1": stat, "EffectArg_2": 0, "EffectArg_3": 0,
                    "EffectPointsMin_1": value, "EffectPointsMin_2": 0, "EffectPointsMin_3": 0,
                    "EffectPointsMax_1": value, "EffectPointsMax_2": 0, "EffectPointsMax_3": 0,
                    "Flags": flags, "MinLevel": required_level,
                }
                for column, expected in expected_enchant_fields.items():
                    if enchant_row.get(column) != expected:
                        self.fail(
                            f"scope spellitemenchantment {enchant_id} ({item_id}): "
                            f"{column}={enchant_row.get(column)!r}, expected {expected}"
                        )

        permanent = self.spec.get("permanent_enhancements", {})
        if isinstance(permanent, Mapping):
            enchant_rows = {
                row.get("ID"): row
                for row in self.table_rows.get("spellitemenchantment_dbc", [])
            }
            for item_id_text, raw_config in sorted(permanent.items()):
                item_id = int(item_id_text)
                item = self.items.get(item_id)
                if item is None:
                    self.fail(f"permanent_enhancements references missing item {item_id}")
                    continue
                if not isinstance(raw_config, Mapping):
                    self.fail(
                        f"permanent_enhancements item {item_id}: config must be an object"
                    )
                    continue
                required_keys = {
                    "use_spell",
                    "enchantment",
                    "effects",
                    "required_level",
                    "native_base_level",
                }
                missing_keys = sorted(required_keys - set(raw_config))
                if missing_keys:
                    self.fail(
                        f"permanent_enhancements item {item_id}: missing key(s) {missing_keys}"
                    )
                    continue
                use_spell_id = int(raw_config["use_spell"])
                enchant_id = int(raw_config["enchantment"])
                required_level = int(raw_config["required_level"])
                native_base_level = int(raw_config["native_base_level"])
                effects = raw_config["effects"]
                if (
                    not isinstance(effects, list)
                    or not effects
                    or any(
                        not isinstance(effect, list)
                        or len(effect) != 2
                        or not all(isinstance(value, int) for value in effect)
                        for effect in effects
                    )
                    or len(effects) > 3
                ):
                    self.fail(
                        f"permanent_enhancements item {item_id}: effects must be 1-3 [stat, value] pairs"
                    )
                    continue

                if item.get("class") != 0 or item.get("subclass") != 6:
                    self.fail(
                        f"permanent enhancement item {item_id}: expected class 0 subclass 6 "
                        f"(item enhancement), got {item.get('class')!r}/{item.get('subclass')!r}"
                    )
                if item.get("bonding") != 0:
                    self.fail(
                        f"permanent enhancement item {item_id}: expected bonding=0 (tradeable), "
                        f"got {item.get('bonding')!r}"
                    )
                if item.get("RequiredLevel") != required_level:
                    self.fail(
                        f"permanent enhancement item {item_id}: RequiredLevel={item.get('RequiredLevel')!r}, "
                        f"expected {required_level}"
                    )
                if item.get("spellid_1") != use_spell_id:
                    self.fail(
                        f"permanent enhancement item {item_id}: spellid_1={item.get('spellid_1')!r}, "
                        f"expected use spell {use_spell_id}"
                    )
                use_row = self.spells.get(use_spell_id)
                if use_row is None:
                    self.fail(
                        f"permanent enhancement item {item_id}: missing use spell_dbc {use_spell_id}"
                    )
                else:
                    expected_spell_fields = {
                        "Effect_1": 53,
                        "Effect_2": 0,
                        "Effect_3": 0,
                        "EffectMiscValue_1": enchant_id,
                        "EquippedItemClass": 4,
                        "EquippedItemSubclass": 31,
                        "EquippedItemInvTypes": 128,
                        "BaseLevel": native_base_level,
                    }
                    for column, expected in expected_spell_fields.items():
                        if use_row.get(column) != expected:
                            self.fail(
                                f"permanent enhancement use spell {use_spell_id} ({item_id}): "
                                f"{column}={use_row.get(column)!r}, expected {expected}"
                            )
                enchant_row = enchant_rows.get(enchant_id)
                if enchant_row is None:
                    self.fail(
                        f"permanent enhancement item {item_id}: missing spellitemenchantment_dbc "
                        f"{enchant_id}"
                    )
                    continue
                if enchant_row.get("Flags") != 1:
                    self.fail(
                        f"spellitemenchantment {enchant_id}: Flags={enchant_row.get('Flags')!r}, expected 1"
                    )
                if enchant_row.get("MinLevel") != required_level:
                    self.fail(
                        f"spellitemenchantment {enchant_id}: MinLevel={enchant_row.get('MinLevel')!r}, "
                        f"expected {required_level}"
                    )
                for index in range(1, 4):
                    if index <= len(effects):
                        stat, value = effects[index - 1]
                        expected_values = {
                            f"Effect_{index}": 5,
                            f"EffectArg_{index}": stat,
                            f"EffectPointsMin_{index}": value,
                            f"EffectPointsMax_{index}": value,
                        }
                    else:
                        expected_values = {
                            f"Effect_{index}": 0,
                            f"EffectArg_{index}": 0,
                            f"EffectPointsMin_{index}": 0,
                            f"EffectPointsMax_{index}": 0,
                        }
                    for column, expected in expected_values.items():
                        if enchant_row.get(column) != expected:
                            self.fail(
                                f"spellitemenchantment {enchant_id}: {column}="
                                f"{enchant_row.get(column)!r}, expected {expected}"
                            )

    # ---------- Enchanting-specific recipe contract ----------

    def _validate_enchanting_content(self) -> None:
        if self.recipe_style != "enchanting":
            return
        spell_dbc = self.load_dbc("Spell.dbc")
        if spell_dbc is None:
            return
        spell_dbc_map = self._dbc_map_cache.get("Spell.dbc", {})
        enchant_rows = {
            row.get("ID"): row
            for row in self.table_rows.get("spellitemenchantment_dbc", [])
        }
        enchant_range = self.ranges.get("spellitemenchantment_dbc", set())

        def check_enchant_effects(
            enchant_id: int, effects: Any, label: str
        ) -> None:
            row = enchant_rows.get(enchant_id)
            if row is None:
                self.fail(f"{label}: missing spellitemenchantment_dbc row {enchant_id}")
                return
            if (
                not isinstance(effects, list)
                or not effects
                or len(effects) > 3
                or any(
                    not isinstance(effect, list)
                    or len(effect) != 3
                    or not all(isinstance(value, int) for value in effect)
                    for effect in effects
                )
            ):
                self.fail(f"{label}: effects must be 1-3 [type, arg, value] triples")
                return
            for index in range(1, 4):
                if index <= len(effects):
                    typ, arg, value = effects[index - 1]
                    points = 0 if typ == 3 else value
                    expected = {
                        f"Effect_{index}": typ,
                        f"EffectArg_{index}": arg,
                        f"EffectPointsMin_{index}": points,
                        f"EffectPointsMax_{index}": points,
                    }
                else:
                    expected = {
                        f"Effect_{index}": 0,
                        f"EffectArg_{index}": 0,
                        f"EffectPointsMin_{index}": 0,
                        f"EffectPointsMax_{index}": 0,
                    }
                for column, expected_value in expected.items():
                    if row.get(column) != expected_value:
                        self.fail(
                            f"{label}: spellitemenchantment {enchant_id} "
                            f"{column}={row.get(column)!r}, expected {expected_value}"
                        )
            for column, expected_value in (
                ("Charges", 0), ("Flags", 0), ("MinLevel", 0)
            ):
                if row.get(column) != expected_value:
                    self.fail(
                        f"{label}: spellitemenchantment {enchant_id} "
                        f"{column}={row.get(column)!r}, expected {expected_value}"
                    )

        referenced_scrolls: set[int] = set()
        for recipe_id, config in sorted(self.enchanting_recipes.items()):
            row = self.spells.get(recipe_id)
            if row is None:
                self.fail(f"enchanting recipe {recipe_id}: missing spell_dbc row")
                continue
            enchant_id = int(config["enchantment"])
            scroll_item = int(config["scroll_item"])
            referenced_scrolls.add(scroll_item)
            if row.get("Effect_1") != 53:
                self.fail(
                    f"enchanting recipe {recipe_id}: Effect_1={row.get('Effect_1')!r}, expected 53"
                )
            if row.get("Effect_2") != 0 or row.get("Effect_3") != 0:
                self.fail(
                    f"enchanting recipe {recipe_id}: Effect_2/Effect_3 must be 0"
                )
            if row.get("EffectMiscValue_1") != enchant_id:
                self.fail(
                    f"enchanting recipe {recipe_id}: EffectMiscValue_1={row.get('EffectMiscValue_1')!r}, expected {enchant_id}"
                )
            if row.get("EffectItemType_1") != scroll_item:
                self.fail(
                    f"enchanting recipe {recipe_id}: EffectItemType_1={row.get('EffectItemType_1')!r}, expected scroll item {scroll_item}"
                )
            if row.get("Name_Lang_enUS") != config.get("name_en"):
                self.fail(
                    f"enchanting recipe {recipe_id}: enUS name {row.get('Name_Lang_enUS')!r} != {config.get('name_en')!r}"
                )
            if row.get("Name_Lang_esES") != config.get("name_es"):
                self.fail(
                    f"enchanting recipe {recipe_id}: esES name {row.get('Name_Lang_esES')!r} != {config.get('name_es')!r}"
                )
            for field_name in (
                "BaseLevel", "EquippedItemClass", "EquippedItemSubclass",
                "EquippedItemInvTypes", "RequiredTotemCategoryID_2",
            ):
                config_key = {
                    "BaseLevel": "base_level",
                    "EquippedItemClass": "equipped_item_class",
                    "EquippedItemSubclass": "equipped_item_subclass",
                    "EquippedItemInvTypes": "equipped_item_inv_types",
                    "RequiredTotemCategoryID_2": None,
                }[field_name]
                expected = 0 if config_key is None else int(config[config_key])
                if row.get(field_name) != expected:
                    self.fail(
                        f"enchanting recipe {recipe_id}: {field_name}={row.get(field_name)!r}, expected {expected}"
                    )
            expected_totem = int(config["totem_category"])
            if row.get("RequiredTotemCategoryID_1") != expected_totem:
                self.fail(
                    f"enchanting recipe {recipe_id}: RequiredTotemCategoryID_1="
                    f"{row.get('RequiredTotemCategoryID_1')!r}, expected {expected_totem}"
                )
            expected_misc_b = 15 if int(config["equipped_item_class"]) == 2 else 14
            if row.get("EffectMiscValueB_1") != expected_misc_b:
                self.fail(
                    f"enchanting recipe {recipe_id}: EffectMiscValueB_1="
                    f"{row.get('EffectMiscValueB_1')!r}, expected {expected_misc_b}"
                )
            sla = self.slas_by_spell.get(recipe_id)
            if sla is not None and sla.get("MinSkillLineRank") != int(config["skill"]):
                self.fail(
                    f"enchanting recipe {recipe_id}: SLA MinSkillLineRank={sla.get('MinSkillLineRank')!r}, expected {config['skill']}"
                )
            expected_reagents = [
                [int(item), int(count)] for item, count in config.get("reagents", [])
            ]
            actual_reagents = []
            for index in range(1, 9):
                item_id = row.get(f"Reagent_{index}")
                count = row.get(f"ReagentCount_{index}")
                if isinstance(item_id, int) and item_id != 0:
                    actual_reagents.append([item_id, count])
            if actual_reagents != expected_reagents:
                self.fail(
                    f"enchanting recipe {recipe_id}: reagents {actual_reagents} != expected {expected_reagents}"
                )
            check_enchant_effects(
                enchant_id, config.get("effects"), f"enchanting recipe {recipe_id}"
            )
            enchant_row = enchant_rows.get(enchant_id)
            if enchant_row is not None:
                if enchant_row.get("Name_Lang_enUS") != config.get("enchant_name_en"):
                    self.fail(
                        f"spellitemenchantment {enchant_id}: enUS name "
                        f"{enchant_row.get('Name_Lang_enUS')!r} != {config.get('enchant_name_en')!r}"
                    )
                if enchant_row.get("Name_Lang_esES") != config.get("enchant_name_es"):
                    self.fail(
                        f"spellitemenchantment {enchant_id}: esES name "
                        f"{enchant_row.get('Name_Lang_esES')!r} != {config.get('enchant_name_es')!r}"
                    )
            scroll_row = self.items.get(scroll_item)
            if scroll_row is None:
                self.fail(f"enchanting recipe {recipe_id}: missing scroll item {scroll_item}")
            else:
                expected_scroll = {
                    "class": 0,
                    "subclass": 6,
                    "bonding": 0,
                    "RequiredSkill": 0,
                    "spellid_1": recipe_id,
                    "spelltrigger_1": 0,
                    "name": "Scroll of " + str(config.get("name_en")),
                }
                for column, expected_value in expected_scroll.items():
                    if scroll_row.get(column) != expected_value:
                        self.fail(
                            f"scroll item {scroll_item}: {column}={scroll_row.get(column)!r}, expected {expected_value}"
                        )
                scroll_locale = self.item_locales.get(scroll_item)
                expected_locale_name = "Pergamino: " + str(config.get("name_es"))
                if scroll_locale is not None and scroll_locale.get("Name") != expected_locale_name:
                    self.fail(
                        f"scroll item {scroll_item}: esES name {scroll_locale.get('Name')!r} != {expected_locale_name!r}"
                    )

        if referenced_scrolls != self.scroll_item_ids:
            missing = sorted(self.scroll_item_ids - referenced_scrolls)
            extra = sorted(referenced_scrolls - self.scroll_item_ids)
            self.fail(
                f"scroll_item_range does not match recipe references: missing={missing[:8]}, extra={extra[:8]}"
            )
        if len(referenced_scrolls) != len(
            [int(cfg["scroll_item"]) for cfg in self.enchanting_recipes.values()]
        ):
            self.fail("multiple enchanting recipes reference the same scroll item")

        for spell_id, config in sorted(self.auxiliary_spells.items()):
            row = self.spells.get(spell_id)
            if row is None:
                self.fail(f"auxiliary spell {spell_id}: missing spell_dbc row")
                continue
            expected_fields = {
                "Effect_1": 6,
                "EffectAura_1": 13,
                "EffectMiscValue_1": int(config["school_mask"]),
                "EffectBasePoints_1": int(config["value"]) - 1,
                "EffectItemType_1": 0,
                "Name_Lang_enUS": config.get("name_en"),
                "Name_Lang_esES": config.get("name_es"),
            }
            for column, expected_value in expected_fields.items():
                if row.get(column) != expected_value:
                    self.fail(
                        f"auxiliary spell {spell_id}: {column}={row.get(column)!r}, expected {expected_value!r}"
                    )

        vendor_formula_ids = {
            int(config["recipe_item"]) for config in self.vendor_recipes.values()
        }
        drop_formula_ids = {
            int(config["recipe_item"]) for config in self.recipe_drops.values()
        }
        formula_spells: dict[int, list[int]] = {}
        for formula_id in sorted(self.recipe_item_ids):
            row = self.items.get(formula_id)
            if row is None:
                continue
            if formula_id in vendor_formula_ids or formula_id in drop_formula_ids:
                expected_flags = 0x40
            else:
                expected_flags = None
            if expected_flags is not None and row.get("Flags") != expected_flags:
                self.fail(
                    f"formula item {formula_id}: Flags={row.get('Flags')!r}, "
                    f"expected {expected_flags}"
                )
            linked_spell = row.get("spellid_2")
            formula_spells.setdefault(linked_spell, []).append(formula_id)
            expected_rank = None
            if linked_spell in self.recipe_ids:
                target_row = self.spells.get(linked_spell)
                if target_row is None:
                    continue
                target_name_en = target_row.get("Name_Lang_enUS")
                target_name_es = target_row.get("Name_Lang_esES")
                sla = self.slas_by_spell.get(linked_spell)
                if sla is not None:
                    expected_rank = sla.get("MinSkillLineRank")
            elif linked_spell in self.existing_formula_spells:
                raw = spell_dbc_map.get(linked_spell)
                if raw is None:
                    self.fail(
                        f"existing formula spell {linked_spell}: not present in Spell.dbc"
                    )
                    continue
                fields = unpack_record(raw)
                target_name_en = read_dbc_string(spell_dbc.string_block, int(fields[136]))
                target_name_es = read_dbc_string(spell_dbc.string_block, int(fields[142]))
                expected_rank = self.existing_formula_spells[linked_spell]
            else:
                continue
            if row.get("name") != "Formula: " + str(target_name_en):
                self.fail(
                    f"formula item {formula_id}: name {row.get('name')!r} != "
                    f"'Formula: {target_name_en}'"
                )
            locale_row = self.item_locales.get(formula_id)
            if locale_row is not None and locale_row.get("Name") != "Fórmula: " + str(target_name_es):
                self.fail(
                    f"formula item {formula_id}: esES name {locale_row.get('Name')!r} != "
                    f"'Fórmula: {target_name_es}'"
                )
            if expected_rank is not None and row.get("RequiredSkillRank") != expected_rank:
                self.fail(
                    f"formula item {formula_id}: RequiredSkillRank="
                    f"{row.get('RequiredSkillRank')!r}, expected {expected_rank}"
                )
            if not str(row.get("description", "")).startswith("Teaches you how to "):
                self.fail(f"formula item {formula_id}: missing English teaching description")
            if locale_row is not None and not str(locale_row.get("Description", "")).startswith("Te enseña a "):
                self.fail(f"formula item {formula_id}: missing Spanish teaching description")
        for recipe_id in sorted(self.recipe_ids):
            formulas = formula_spells.get(recipe_id, [])
            if recipe_id in self.trainer_recipe_ids:
                if formulas:
                    self.fail(f"trainer recipe {recipe_id} must not have a formula item")
            elif len(formulas) != 1:
                self.fail(
                    f"non-trainer recipe {recipe_id} must have exactly one formula item, got {len(formulas)}"
                )
        for spell_id in sorted(self.existing_formula_spells):
            formulas = formula_spells.get(spell_id, [])
            if len(formulas) != 1:
                self.fail(
                    f"existing formula spell {spell_id} must have exactly one new formula item, got {len(formulas)}"
                )

        clone_ids: set[int] = set()
        for spell_id, config in sorted(self.existing_enchantment_clones.items()):
            enchant_id = int(config["enchantment"])
            if enchant_id in clone_ids:
                self.fail(f"duplicate existing_enchantment_clones enchantment {enchant_id}")
            clone_ids.add(enchant_id)
            if enchant_id not in enchant_range:
                self.fail(
                    f"existing clone {spell_id}: enchantment {enchant_id} is not in spellitemenchantment range"
                )
            check_enchant_effects(
                enchant_id, config.get("effects"), f"existing clone {spell_id}"
            )
            enchant_row = enchant_rows.get(enchant_id)
            if enchant_row is not None:
                if enchant_row.get("Name_Lang_enUS") != config.get("name_en"):
                    self.fail(
                        f"existing clone enchantment {enchant_id}: enUS name "
                        f"{enchant_row.get('Name_Lang_enUS')!r} != {config.get('name_en')!r}"
                    )
                if enchant_row.get("Name_Lang_esES") != config.get("name_es"):
                    self.fail(
                        f"existing clone enchantment {enchant_id}: esES name "
                        f"{enchant_row.get('Name_Lang_esES')!r} != {config.get('name_es')!r}"
                    )
            raw = spell_dbc_map.get(spell_id)
            if raw is None:
                self.fail(f"existing clone spell {spell_id}: not present in Spell.dbc")
                continue
            fields = unpack_record(raw)
            if int(fields[71]) != 53:
                self.fail(f"existing clone spell {spell_id}: tracked Spell.dbc Effect_1 is not 53")
            if int(fields[110]) != enchant_id:
                self.fail(
                    f"existing clone spell {spell_id}: tracked Spell.dbc EffectMiscValue_1="
                    f"{int(fields[110])}, expected {enchant_id}"
                )
            if int(fields[38]) != int(config["base_level"]):
                self.fail(
                    f"existing clone spell {spell_id}: tracked Spell.dbc BaseLevel="
                    f"{int(fields[38])}, expected {config['base_level']}"
                )
        new_enchant_refs = {
            int(config["enchantment"]) for config in self.enchanting_recipes.values()
        }
        mastery_enchant_cfg = self.spec.get("mastery", {}).get("enchantments", {})
        mastery_enchant_refs = {
            int(config["enchantment"])
            for config in mastery_enchant_cfg.values()
            if isinstance(config, Mapping) and "enchantment" in config
        }
        if new_enchant_refs & clone_ids:
            self.fail(
                f"enchanting_recipes and existing_enchantment_clones share enchantment ID(s): "
                f"{sorted(new_enchant_refs & clone_ids)[:8]}"
            )
        if mastery_enchant_refs & (new_enchant_refs | clone_ids):
            self.fail(
                "mastery enchantments share spellitemenchantment IDs with existing recipes/clones: "
                f"{sorted(mastery_enchant_refs & (new_enchant_refs | clone_ids))[:8]}"
            )
        covered_enchantments = new_enchant_refs | clone_ids | mastery_enchant_refs
        if covered_enchantments != enchant_range:
            self.fail(
                "spellitemenchantment range is not covered exactly by new recipes, mastery enchantments and existing clones: "
                f"missing={sorted(enchant_range - covered_enchantments)[:8]}, "
                f"extra={sorted(covered_enchantments - enchant_range)[:8]}"
            )

    # ---------- DBC overlay and locale checks ----------

    def _table_columns(self, table: str) -> tuple[str, ...] | None:
        columns = self.table_columns.get(table)
        if columns is None:
            self.fail(f"no INSERT column list available for overlay table {table}")
            return None
        return columns

    def _validate_dbc_overlays(self) -> None:
        for table in (
            "item_dbc",
            "spell_dbc",
            "skilllineability_dbc",
            "spellitemenchantment_dbc",
            "itemlimitcategory_dbc",
        ):
            if table not in self.ranges:
                continue
            dbc_name = TABLE_DBC[table]
            dbc = self.load_dbc(dbc_name)
            if dbc is None:
                continue
            columns = self._table_columns(table)
            if columns is None:
                continue
            self._check_overlay_columns(table, dbc, columns)
            dbc_map = self._dbc_map_cache.get(dbc_name, {})
            expected_ids = self.ranges[table]
            missing = expected_ids - set(dbc_map)
            if missing:
                self.fail(
                    f"{dbc_name}: missing {len(missing)} expected ID(s): {sorted(missing)[:8]}"
                )
            rows = self.table_rows.get(table, [])
            for row in rows:
                record_id = row.get(ID_COLUMN[table])
                if record_id not in expected_ids:
                    continue
                raw = dbc_map.get(record_id)
                if raw is None:
                    continue
                self._compare_overlay_row(
                    table,
                    dbc,
                    columns,
                    row,
                    record_id,
                    is_new=table in TABLE_LOCALE_GROUPS,
                )
            if table in ("spell_dbc", "spellitemenchantment_dbc"):
                ids = {row.get("ID") for row in rows}
                self.summary[f"{table}_overlay_rows_checked"] = len(ids)

    def _check_overlay_columns(
        self, table: str, dbc: DBCFile, columns: tuple[str, ...]
    ) -> None:
        if len(columns) != dbc.header.field_count:
            self.fail(
                f"{table}: SQL column count {len(columns)} != {dbc.path.name} field count {dbc.header.field_count}"
            )
            return
        groups = TABLE_LOCALE_GROUPS.get(table, {})
        for group, start in groups.items():
            if columns[start] != f"{group}_Lang_enUS":
                self.fail(
                    f"{table}: column {start} is {columns[start]!r}, expected {group}_Lang_enUS"
                )
            label_index = start + SQL_LOCALE_LABEL_SLOTS["esES"]
            if columns[label_index] != f"{group}_Lang_esES":
                self.fail(
                    f"{table}: column {label_index} is {columns[label_index]!r}, expected {group}_Lang_esES"
                )

    def _compare_overlay_row(
        self,
        table: str,
        dbc: DBCFile,
        columns: tuple[str, ...],
        row: Mapping[str, Any],
        record_id: int,
        *,
        is_new: bool,
    ) -> None:
        raw = self._dbc_map_cache.get(dbc.path.name, {}).get(record_id)
        if raw is None:
            return
        fields = unpack_record(raw)
        if len(columns) != len(fields):
            return
        groups = TABLE_LOCALE_GROUPS.get(table, {})
        locale_index: dict[int, tuple[str, int, int]] = {}
        for group, start in groups.items():
            for offset in range(16):
                locale_index[start + offset] = (group, start, offset)
        for index in range(len(fields)):
            column = columns[index]
            sql_value = row.get(column)
            if index in locale_index:
                _group, start, offset = locale_index[index]
                dbc_text = read_dbc_string(dbc.string_block, int(fields[index]))
                actual_es = read_dbc_string(
                    dbc.string_block,
                    int(fields[start + DBC_LOCALE_SLOTS["esES"]]),
                )
                if offset == SQL_LOCALE_LABEL_SLOTS["esES"]:
                    expected_text = actual_es
                else:
                    expected_text = dbc_text
                text_value = "" if sql_value is None else str(sql_value)
                if text_value != expected_text:
                    self.fail(
                        f"{table} ID {record_id}: column {column} (field {index}) is {text_value!r}, expected {expected_text!r}"
                    )
            else:
                if not _numeric_matches(sql_value, int(fields[index])):
                    self.fail(
                        f"{table} ID {record_id}: column {column} (field {index}) is {sql_value!r}, expected DBC value {int(fields[index])}"
                    )
        if is_new:
            self._check_new_locale_layout(table, dbc, columns, row, record_id, fields)

    def _check_new_locale_layout(
        self,
        table: str,
        dbc: DBCFile,
        columns: tuple[str, ...],
        row: Mapping[str, Any],
        record_id: int,
        fields: tuple[int, ...],
    ) -> None:
        groups = TABLE_LOCALE_GROUPS.get(table, {})
        for group, start in groups.items():
            decoded = [
                read_dbc_string(dbc.string_block, int(fields[start + slot]))
                for slot in range(16)
            ]
            unexpected = [
                slot for slot in range(16) if slot not in (0, 6) and decoded[slot]
            ]
            if unexpected:
                self.fail(
                    f"{table} ID {record_id}: new DBC row {group} has text in unexpected locale slot(s) {unexpected} (3.3.5a enUS=0, esES=6)"
                )
            sql_slots = []
            for slot in range(16):
                value = row.get(columns[start + slot])
                sql_slots.append("" if value is None else str(value))
            for slot in range(16):
                if slot not in (0, 6, 9) and sql_slots[slot]:
                    self.fail(
                        f"{table} ID {record_id}: new SQL row {group} has stray text in locale slot offset {slot} ({columns[start + slot]})"
                    )
            en_text = decoded[0]
            es_text = decoded[6]
            if sql_slots[0] != en_text or sql_slots[6] != es_text:
                self.fail(
                    f"{table} ID {record_id}: new SQL row {group} must contain the DBC enUS text at offset 0 and esES text at offset 6"
                )
            if sql_slots[9] != es_text:
                self.fail(
                    f"{table} ID {record_id}: new SQL row {group} labeled {group}_Lang_esES (offset 9) must mirror the DBC esES text"
                )
            if group == "Name":
                if not en_text.strip() or not es_text.strip():
                    self.fail(
                        f"{table} ID {record_id}: new row {group} requires both enUS and esES text"
                    )
            elif bool(en_text) != bool(es_text):
                self.fail(
                    f"{table} ID {record_id}: new row {group} must have both enUS and esES text or both empty"
                )

    # ---------- existing row updates ----------

    def _validate_existing_updates(self) -> None:
        existing = self.spec.get("existing_updates")
        if not existing:
            return
        relative = existing.get("sql")
        if not relative:
            return
        path = self.path(relative)
        if not path.is_file():
            self.fail(f"missing existing-updates SQL file: {path}")
            return
        try:
            sql = parse_sql_file(path)
        except (SQLParseError, OSError) as exc:
            self.fail(f"failed to parse existing-updates SQL: {exc}")
            return
        if not re.search(r"\bSTART\s+TRANSACTION\b", sql.text, re.IGNORECASE):
            self.fail(f"{relative}: missing START TRANSACTION")
        if not re.search(r"\bCOMMIT\b", sql.text, re.IGNORECASE):
            self.fail(f"{relative}: missing COMMIT")
        if sql.deletes:
            self.fail(
                f"{relative}: existing-updates SQL must not DELETE base rows; restore/inverse SQL belongs in deployment docs"
            )

        inserted_ids_by_table: dict[str, set[int]] = {}
        for insert in sql.inserts:
            if not insert.ignore:
                self.fail(
                    f"{relative}:{insert.line}: existing-updates INSERT into {insert.table} must use INSERT IGNORE"
                )
            if insert.table not in TABLE_DBC:
                self.fail(
                    f"{relative}:{insert.line}: unsupported existing-updates INSERT table {insert.table}"
                )
                continue
            dbc_name = TABLE_DBC[insert.table]
            dbc = self.load_dbc(dbc_name)
            if dbc is None:
                continue
            columns = self._table_columns(insert.table)
            if columns is None:
                continue
            if columns != insert.columns:
                self.fail(
                    f"{relative}:{insert.line}: existing-updates INSERT {insert.table} column list differs from new-content schema"
                )
                continue
            self._check_overlay_columns(insert.table, dbc, columns)
            expected_ids = self.ranges.get(insert.table, set())
            dbc_map = self._dbc_map_cache.get(dbc_name, {})
            for row in insert.rows:
                record_id = row.get("ID")
                if record_id in expected_ids:
                    self.fail(
                        f"{relative}: existing-updates INSERT {insert.table} ID {record_id} is inside the owned new range"
                    )
                if record_id not in dbc_map:
                    self.fail(
                        f"{relative}: existing-updates INSERT {insert.table} ID {record_id} is not present in {dbc_name}"
                    )
                    continue
                inserted_ids_by_table.setdefault(insert.table, set()).add(record_id)
                self._compare_overlay_row(
                    insert.table,
                    dbc,
                    columns,
                    row,
                    record_id,
                    is_new=False,
                )

        update_counter = Counter(update.table for update in sql.updates)
        configured_tables = {
            key: value
            for key, value in existing.items()
            if key != "sql" and isinstance(value, dict)
        }
        for table, config in configured_tables.items():
            expected_count = config.get("count")
            actual_count = update_counter.get(table, 0)
            if expected_count is not None and actual_count != expected_count:
                self.fail(
                    f"{relative}: {table} UPDATE count {actual_count} != expected {expected_count}"
                )
            allowed = set(config.get("allowed_columns", ()))
            if not allowed:
                self.fail(
                    f"{relative}: existing_updates.{table} must declare allowed_columns"
                )
            targets: list[int] = []
            id_column = config.get("target_column", "entry" if table == "item_template" else "ID")
            allow_extra = bool(config.get("allow_extra_conditions"))
            for update in (candidate for candidate in sql.updates if candidate.table == table):
                if table == "trainer_spell":
                    parsed = _parse_trainer_spell_where(update.where)
                    if parsed is None:
                        self.fail(
                            f"{relative}:{update.line}: trainer_spell UPDATE must match "
                            "`SpellId = <id> AND TrainerId IN (<trainer_ids>)`"
                        )
                        continue
                    target, trainer_ids = parsed
                    expected_trainers = tuple(
                        sorted(int(value) for value in self.spec.get("trainer_ids", ()))
                    )
                    if not expected_trainers:
                        self.fail(
                            f"{relative}:{update.line}: spec has no trainer_ids for trainer_spell validation"
                        )
                    elif trainer_ids != expected_trainers:
                        self.fail(
                            f"{relative}:{update.line}: trainer_spell UPDATE TrainerId set "
                            f"{list(trainer_ids)} != configured trainer_ids {list(expected_trainers)}"
                        )
                elif allow_extra:
                    target = _where_equality_target(update.where, id_column)
                else:
                    target = _single_equality_target(update.where, id_column)
                if target is None:
                    self.fail(
                        f"{relative}:{update.line}: {table} UPDATE must target a single {id_column} = <id>"
                    )
                    continue
                targets.append(target)
                if target in self.ranges.get(table, set()):
                    self.fail(
                        f"{relative}:{update.line}: {table} UPDATE modifies owned new ID {target}"
                    )
                bad_columns = sorted(set(update.assignments) - allowed)
                if bad_columns:
                    self.fail(
                        f"{relative}:{update.line}: {table} UPDATE ID {target} modifies disallowed column(s) {bad_columns}"
                    )
                if not update.assignments:
                    self.fail(f"{relative}:{update.line}: {table} UPDATE has no assignments")
                if table in ("spell_dbc", "skilllineability_dbc"):
                    self._validate_existing_dbc_update(update, target, table)
            if len(targets) != len(set(targets)):
                self.fail(f"{relative}: duplicate {table} UPDATE targets")
            if table in ("spell_dbc", "skilllineability_dbc") and targets:
                missing_insert = sorted(set(targets) - inserted_ids_by_table.get(table, set()))
                if missing_insert:
                    self.fail(
                        f"{relative}: {table} UPDATE targets without an INSERT IGNORE overlay row: {missing_insert[:8]}"
                    )
        unexpected_updates = set(update_counter) - set(configured_tables)
        if unexpected_updates:
            self.fail(
                f"{relative}: unexpected UPDATE table(s): {sorted(unexpected_updates)}"
            )
        if self.recipe_style == "enchanting":
            spell_updates_by_target: dict[int, dict[str, Any]] = {}
            for update in sql.updates:
                if update.table != "spell_dbc":
                    continue
                target = _single_equality_target(update.where, "ID")
                if target is not None:
                    spell_updates_by_target[target] = update.assignments
            for spell_id, config in sorted(self.existing_enchantment_clones.items()):
                assignments = spell_updates_by_target.get(spell_id)
                if assignments is None:
                    self.fail(
                        f"{relative}: missing spell_dbc UPDATE for enchanted clone spell {spell_id}"
                    )
                    continue
                expected_enchant = int(config["enchantment"])
                if assignments.get("EffectMiscValue_1") != expected_enchant:
                    self.fail(
                        f"{relative}: spell_dbc UPDATE ID {spell_id} EffectMiscValue_1="
                        f"{assignments.get('EffectMiscValue_1')!r}, expected {expected_enchant}"
                    )
                expected_base = int(config["base_level"])
                if assignments.get("BaseLevel") != expected_base:
                    self.fail(
                        f"{relative}: spell_dbc UPDATE ID {spell_id} BaseLevel="
                        f"{assignments.get('BaseLevel')!r}, expected {expected_base}"
                    )
        self.summary["existing_item_updates"] = update_counter.get("item_template", 0)
        self.summary["existing_spell_updates"] = update_counter.get("spell_dbc", 0)

    def _validate_existing_dbc_update(
        self,
        update: Any,
        target: int,
        table: str,
    ) -> None:
        dbc_name = TABLE_DBC[table]
        dbc = self.load_dbc(dbc_name)
        if dbc is None:
            return
        columns = self._table_columns(table)
        if columns is None:
            return
        column_indices = {name: index for index, name in enumerate(columns)}
        raw = self._dbc_map_cache.get(dbc_name, {}).get(target)
        if raw is None:
            self.fail(
                f"existing {table} UPDATE target {target} is not present in {dbc_name}"
            )
            return
        fields = unpack_record(raw)
        locale_groups = TABLE_LOCALE_GROUPS.get(table, {})
        for column, value in sorted(update.assignments.items()):
            if column not in column_indices:
                self.fail(f"{table} UPDATE target {target}: unknown column {column!r}")
                continue
            field_index = column_indices[column]
            locale_match = None
            for group, start in locale_groups.items():
                if start <= field_index < start + 16:
                    locale_match = (group, start, field_index - start)
                    break
            if locale_match is not None:
                _group, start, offset = locale_match
                if offset == SQL_LOCALE_LABEL_SLOTS["esES"]:
                    dbc_field_index = start + DBC_LOCALE_SLOTS["esES"]
                else:
                    dbc_field_index = field_index
                expected_text = read_dbc_string(
                    dbc.string_block, int(fields[dbc_field_index])
                )
                if str(value) != expected_text:
                    self.fail(
                        f"{table} UPDATE target {target}: {column}={value!r} does not match tracked DBC text {expected_text!r}"
                    )
                continue
            if not _numeric_matches(value, int(fields[field_index])):
                self.fail(
                    f"{table} UPDATE target {target}: {column}={value!r} does not match tracked DBC value {int(fields[field_index])}"
                )
        if locale_groups:
            for group, start in locale_groups.items():
                label_col = columns[start + SQL_LOCALE_LABEL_SLOTS["esES"]]
                positional_col = columns[start + DBC_LOCALE_SLOTS["esES"]]
                if label_col in update.assignments or positional_col in update.assignments:
                    if (
                        label_col not in update.assignments
                        or positional_col not in update.assignments
                    ):
                        self.fail(
                            f"{table} UPDATE target {target}: Spanish locale update must set "
                            f"both {positional_col} (+6) and {label_col} (+9)"
                        )
                    elif update.assignments[label_col] != update.assignments[positional_col]:
                        self.fail(
                            f"{table} UPDATE target {target}: {positional_col} and "
                            f"{label_col} must contain the same Spanish text"
                        )

    # ---------- rollback docs ----------

    def _validate_rollback_documentation(self) -> None:
        existing = self.spec.get("existing_updates")
        if not existing:
            return
        doc_path = self.path(self.spec["feature_doc"])
        if not doc_path.is_file():
            return
        text = doc_path.read_text(encoding="utf-8")
        lower = text.lower()
        if not re.search(r"\b(rollback|roll\s*back|revert|restaur)", lower):
            self.fail(
                f"{self.spec['feature_doc']}: missing rollback/removal documentation for modified existing rows"
            )
        if not re.search(r"\b(restore|revert|backup|inverse sql|restaur)", lower):
            self.fail(
                f"{self.spec['feature_doc']}: rollback documentation must state how to restore existing rows"
            )
        for table, config in existing.items():
            if not isinstance(config, dict):
                continue
            if table.lower() not in lower:
                self.fail(
                    f"{self.spec['feature_doc']}: rollback documentation does not mention modified table {table}"
                )
            count = config.get("count")
            if isinstance(count, int) and str(count) not in text:
                self.fail(
                    f"{self.spec['feature_doc']}: rollback documentation does not mention affected count {count} for {table}"
                )

    # ---------- client patches ----------

    def _validate_client_patches(self) -> None:
        patches = self.spec.get("client_patches") or {}
        root_paths = patches.get("root") or []
        locale_paths = patches.get("locale") or []
        required_root_members = [
            f"DBFilesClient\\{TABLE_DBC[table]}"
            for table in ROOT_PATCH_DBC_TABLES
            if table in self.ranges
        ]
        required_locale_members = ["DBFilesClient\\Spell.dbc"]

        def check_archive(
            relative: str, required_members: list[str], tracked_tables: dict[str, str]
        ) -> MPQArchive | None:
            path = self.path(relative)
            if not path.is_file():
                self.fail(f"missing client patch: {path}")
                return None
            try:
                archive = MPQArchive(path)
            except (MPQError, OSError) as exc:
                self.fail(f"cannot read client patch {relative}: {exc}")
                return None
            for error in archive.validate():
                self.fail(f"{relative}: {error}")
            for member in required_members:
                if archive.lookup(member) is None:
                    self.fail(f"{relative}: missing required member {member}")
                    continue
                dbc_name = tracked_tables.get(member)
                if dbc_name is not None:
                    tracked_path = self.path(self.spec.get("dbc_dir", "dbc")) / dbc_name
                    if tracked_path.is_file():
                        if archive.read_file(member) != tracked_path.read_bytes():
                            self.fail(
                                f"{relative}: member {member} does not match tracked {tracked_path}"
                            )
            return archive

        root_tracked = {
            f"DBFilesClient\\{TABLE_DBC[table]}": TABLE_DBC[table]
            for table in ROOT_PATCH_DBC_TABLES
            if table in self.ranges
        }
        locale_tracked = {"DBFilesClient\\Spell.dbc": "Spell.dbc"}
        for relative in root_paths:
            check_archive(relative, required_root_members, root_tracked)
        locale_archives: list[tuple[str, bytes]] = []
        for relative in locale_paths:
            check_archive(relative, required_locale_members, locale_tracked)
            path = self.path(relative)
            if path.is_file():
                locale_archives.append((relative, path.read_bytes()))
        if len(locale_archives) >= 2 and patches.get(
            "locale_patches_byte_identical", True
        ):
            first_name, first_bytes = locale_archives[0]
            for relative, data in locale_archives[1:]:
                if data != first_bytes:
                    self.fail(
                        f"locale patches differ: {first_name} and {relative} must be byte-identical"
                    )

    # ---------- mastery tier contract ----------

    def _validate_mastery(self) -> None:
        mastery = self.spec.get("mastery")
        if not mastery:
            return
        skill_line = int(self.spec["skill_line_id"])
        prefix_en, prefix_es = MASTERY_PATTERN_PREFIXES.get(skill_line, ("", ""))
        if not prefix_en:
            self.fail(f"mastery: no pattern prefix configured for skill line {skill_line}")
        tiers = self.mastery_tiers
        master = mastery.get("master")
        if not isinstance(master, Mapping):
            self.fail("mastery.master must be an object")
            return
        master_entry = int(master["entry"])
        master_guid = int(master["guid"])
        master_map = int(master["map"])
        display_id = int(master["display_id"])
        breadcrumb = int(mastery["breadcrumb_quest"])

        # --- quest template / addon / locale / dialogue tables ---
        quest_rows = {row.get("ID"): row for row in self.table_rows.get("quest_template", [])}
        addon_rows = {row.get("ID"): row for row in self.table_rows.get("quest_template_addon", [])}
        if set(quest_rows) != self.mastery_quest_ids:
            self.fail(
                f"mastery quest_template IDs {sorted(quest_rows)} != expected {sorted(self.mastery_quest_ids)}"
            )
        if set(addon_rows) != self.mastery_quest_ids:
            self.fail(
                f"mastery quest_template_addon IDs {sorted(addon_rows)} != expected {sorted(self.mastery_quest_ids)}"
            )
        expected_chain = {
            breadcrumb: {"prev": 0, "next": tiers["t1"]["quest"], "skill": 150, "level": tiers["t1"]["level"]},
            tiers["t1"]["quest"]: {"prev": breadcrumb, "next": tiers["t2"]["quest"], "skill": 150, "level": tiers["t1"]["level"]},
            tiers["t2"]["quest"]: {"prev": tiers["t1"]["quest"], "next": 0, "skill": 225, "level": tiers["t2"]["level"]},
        }
        for qid, expected in expected_chain.items():
            row = quest_rows.get(qid)
            if row is None:
                self.fail(f"mastery quest {qid}: missing quest_template row")
                continue
            if row.get("QuestType") != 2:
                self.fail(f"mastery quest {qid}: QuestType={row.get('QuestType')!r}, expected 2")
            if row.get("MinLevel") != expected["level"]:
                self.fail(f"mastery quest {qid}: MinLevel={row.get('MinLevel')!r}, expected {expected['level']}")
            if row.get("QuestLevel") != expected["level"]:
                self.fail(f"mastery quest {qid}: QuestLevel={row.get('QuestLevel')!r}, expected {expected['level']}")
            if row.get("RewardNextQuest") != expected["next"]:
                self.fail(
                    f"mastery quest {qid}: RewardNextQuest={row.get('RewardNextQuest')!r}, expected {expected['next']}"
                )
            if row.get("AllowableRaces") != 0:
                self.fail(f"mastery quest {qid}: AllowableRaces={row.get('AllowableRaces')!r}, expected 0")
            for field in ("RewardXPDifficulty", "RewardMoney", "RewardMoneyDifficulty", "RewardDisplaySpell", "RewardSpell", "Flags"):
                if row.get(field) != 0:
                    self.fail(f"mastery quest {qid}: {field}={row.get(field)!r}, expected 0")
            for field in ("LogTitle", "LogDescription", "QuestDescription", "QuestCompletionLog"):
                if not isinstance(row.get(field), str) or not row[field].strip():
                    self.fail(f"mastery quest {qid}: {field} must be non-empty")
            tier_cfg = tiers["t1"] if qid == tiers["t1"]["quest"] else (tiers["t2"] if qid == tiers["t2"]["quest"] else None)
            expected_required = tier_cfg["quest_item"] if tier_cfg else 0
            expected_patterns = [
                int(option["pattern_item"]) for option in tier_cfg["options"]
            ] if tier_cfg else []
            if expected_patterns and len(expected_patterns) > 4:
                self.fail(
                    f"mastery quest {qid}: {len(expected_patterns)} patterns exceed 4 fixed reward slots"
                )
            actual_rewards: list[tuple[int, int]] = []
            for idx in range(1, 5):
                item_value = row.get(f"RewardItem{idx}")
                amount_value = row.get(f"RewardAmount{idx}")
                item_value = 0 if item_value is None else int(item_value)
                amount_value = 0 if amount_value is None else int(amount_value)
                if item_value == 0:
                    if amount_value != 0:
                        self.fail(
                            f"mastery quest {qid}: RewardAmount{idx}={amount_value} without RewardItem{idx}"
                        )
                    continue
                if amount_value != 1:
                    self.fail(
                        f"mastery quest {qid}: RewardItem{idx}={item_value} has amount {amount_value}, expected 1"
                    )
                actual_rewards.append((item_value, amount_value))
            actual_patterns = [item for item, _amount in actual_rewards]
            if len(actual_patterns) != len(set(actual_patterns)):
                self.fail(f"mastery quest {qid}: duplicate RewardItem entries")
            if set(actual_patterns) != set(expected_patterns) or len(actual_patterns) != len(expected_patterns):
                self.fail(
                    f"mastery quest {qid}: reward patterns {sorted(actual_patterns)} != expected {sorted(expected_patterns)}"
                )
            for idx in range(1, 7):
                choice_id = row.get(f"RewardChoiceItemID{idx}")
                choice_qty = row.get(f"RewardChoiceItemQuantity{idx}")
                if choice_id not in (0, None) or choice_qty not in (0, None):
                    self.fail(
                        f"mastery quest {qid}: unexpected reward choice {idx} "
                        f"({choice_id!r}/{choice_qty!r}); all patterns are fixed rewards"
                    )
            if row.get("RequiredItemId1") != expected_required or row.get("RequiredItemCount1") != (1 if expected_required else 0):
                self.fail(
                    f"mastery quest {qid}: required item {row.get('RequiredItemId1')!r}/{row.get('RequiredItemCount1')!r}, expected {expected_required}/1"
                )
            for idx in (1, 2, 3, 4):
                if row.get(f"RequiredNpcOrGo{idx}") not in (0, None) or row.get(f"RequiredNpcOrGoCount{idx}") not in (0, None):
                    self.fail(f"mastery quest {qid}: unexpected RequiredNpcOrGo{idx}")
            for idx in range(2, 7):
                if row.get(f"RequiredItemId{idx}") not in (0, None) or row.get(f"RequiredItemCount{idx}") not in (0, None):
                    self.fail(f"mastery quest {qid}: unexpected RequiredItem{idx}")
            addon = addon_rows.get(qid)
            if addon is not None:
                if addon.get("AllowableClasses") != 0:
                    self.fail(f"mastery quest addon {qid}: AllowableClasses={addon.get('AllowableClasses')!r}, expected 0")
                if addon.get("RequiredSkillID") != skill_line:
                    self.fail(
                        f"mastery quest addon {qid}: RequiredSkillID={addon.get('RequiredSkillID')!r}, expected {skill_line}"
                    )
                if addon.get("RequiredSkillPoints") != expected["skill"]:
                    self.fail(
                        f"mastery quest addon {qid}: RequiredSkillPoints={addon.get('RequiredSkillPoints')!r}, expected {expected['skill']}"
                    )
                if addon.get("PrevQuestID") != expected["prev"]:
                    self.fail(
                        f"mastery quest addon {qid}: PrevQuestID={addon.get('PrevQuestID')!r}, expected {expected['prev']}"
                    )
                if addon.get("NextQuestID") != expected["next"]:
                    self.fail(
                        f"mastery quest addon {qid}: NextQuestID={addon.get('NextQuestID')!r}, expected {expected['next']}"
                    )
            for table, required_fields in (
                ("quest_template_locale", ("Title", "Details", "Objectives")),
                ("quest_request_items", ("CompletionText",)),
                ("quest_offer_reward", ("RewardText",)),
            ):
                rows = [r for r in self.table_rows.get(table, []) if r.get("ID") == qid]
                if len(rows) != 1:
                    self.fail(f"mastery quest {qid}: expected 1 {table} row, got {len(rows)}")
                    continue
                for field in required_fields:
                    if not isinstance(rows[0].get(field), str) or not rows[0][field].strip():
                        self.fail(f"mastery quest {qid}: {table}.{field} must be non-empty")
            for table in ("quest_template_locale", "quest_request_items_locale", "quest_offer_reward_locale"):
                rows = [r for r in self.table_rows.get(table, []) if r.get("ID") == qid]
                if len(rows) != 1 or rows[0].get("locale") != "esES":
                    self.fail(f"mastery quest {qid}: expected 1 {table} esES row")
                    continue
                field = {"quest_template_locale": "Title", "quest_request_items_locale": "CompletionText",
                         "quest_offer_reward_locale": "RewardText"}[table]
                if not isinstance(rows[0].get(field), str) or not rows[0][field].strip():
                    self.fail(f"mastery quest {qid}: {table}.{field} must be non-empty")

        # --- quest relations ---
        expected_starters = {(trainer, breadcrumb) for trainer in self.mastery_breadcrumb_trainers}
        for tier in tiers.values():
            expected_starters.add((master_entry, tier["quest"]))
        actual_starters = [
            (row.get("id"), row.get("quest")) for row in self.table_rows.get("creature_queststarter", [])
        ]
        if len(actual_starters) != len(set(actual_starters)):
            self.fail("duplicate creature_queststarter rows in mastery block")
        if set(actual_starters) != expected_starters:
            self.fail(
                f"mastery creature_queststarter rows {sorted(actual_starters)} != expected {sorted(expected_starters)}"
            )
        expected_enders = {(master_entry, qid) for qid in self.mastery_quest_ids}
        actual_enders = [
            (row.get("id"), row.get("quest")) for row in self.table_rows.get("creature_questender", [])
        ]
        if len(actual_enders) != len(set(actual_enders)):
            self.fail("duplicate creature_questender rows in mastery block")
        if set(actual_enders) != expected_enders:
            self.fail(
                f"mastery creature_questender rows {sorted(actual_enders)} != expected {sorted(expected_enders)}"
            )

        # --- trainer npcflag updates in the existing-updates SQL ---
        existing_updates = self.spec.get("existing_updates")
        if existing_updates and existing_updates.get("sql"):
            update_path = self.path(existing_updates["sql"])
            if update_path.is_file():
                try:
                    update_sql = parse_sql_file(update_path)
                except (SQLParseError, OSError) as exc:
                    self.fail(f"cannot parse existing-updates SQL for mastery trainer flags: {exc}")
                    update_sql = None
                if update_sql is not None:
                    flag_targets: dict[int, Any] = {}
                    for update in update_sql.updates:
                        if update.table != "creature_template":
                            continue
                        target = _single_equality_target(update.where, "entry")
                        if target is not None and "npcflag" in update.assignments:
                            flag_targets[target] = update.assignments["npcflag"]
                    missing_trainers = [t for t in self.mastery_breadcrumb_trainers if t not in flag_targets]
                    if missing_trainers:
                        self.fail(
                            f"mastery breadcrumb trainers missing creature_template npcflag update: {missing_trainers}"
                        )
                    for trainer_id in self.mastery_breadcrumb_trainers:
                        value = flag_targets.get(trainer_id)
                        if trainer_id in flag_targets and value != 83:
                            self.fail(
                                f"mastery breadcrumb trainer {trainer_id}: npcflag update value {value!r}, expected 83 "
                                "(gossip 1 + questgiver 2 + trainer 16 + profession trainer 64)"
                            )

        # --- tier items, patterns, loot, NPC and quests ---
        self.load_dbc("ItemDisplayInfo.dbc")
        item_display_ids = set(self._dbc_map_cache.get("ItemDisplayInfo.dbc", {}))
        for tier_name, td in tiers.items():
            tier_rank = td["skill"]
            tier_level = td["level"]
            tier_ilvl = td["item_level"]
            quest_item_id = td["quest_item"]
            boss_id = td["boss"]
            quest_id = td["quest"]

            for option in td["options"]:
                crafted_id = option["crafted_item"]
                pattern_id = option["pattern_item"]
                recipe_id = option["recipe_spell"]

                crafted = self.items.get(crafted_id)
                if crafted is None:
                    self.fail(f"mastery {tier_name}: missing crafted item {crafted_id}")
                else:
                    expected = {
                        "Quality": 4, "bonding": 1, "ItemLevel": tier_ilvl, "RequiredLevel": tier_level,
                        "RequiredSkill": 0, "RequiredSkillRank": 0, "DisenchantID": 0, "RequiredDisenchantSkill": -1,
                    }
                    for column, expected_value in expected.items():
                        if crafted.get(column) != expected_value:
                            self.fail(
                                f"mastery crafted item {crafted_id}: {column}={crafted.get(column)!r}, expected {expected_value}"
                            )
                    if "display_id" in option:
                        expected_display = int(option["display_id"])
                        if crafted.get("displayid") != expected_display:
                            self.fail(
                                f"mastery crafted item {crafted_id}: displayid={crafted.get('displayid')!r}, expected {expected_display}"
                            )
                        if expected_display not in item_display_ids:
                            self.fail(
                                f"mastery crafted item {crafted_id}: display ID {expected_display} not present in ItemDisplayInfo.dbc"
                            )
                recipe_row = self.spells.get(recipe_id)
                if recipe_row is None:
                    self.fail(f"mastery recipe {recipe_id}: missing spell_dbc row")
                else:
                    if recipe_row.get("Effect_1") != 24 or recipe_row.get("EffectItemType_1") != crafted_id:
                        self.fail(
                            f"mastery recipe {recipe_id}: expected Effect_1=24 and EffectItemType_1={crafted_id}"
                        )
                    if crafted is not None and recipe_row.get("Name_Lang_enUS") != crafted.get("name"):
                        self.fail(
                            f"mastery recipe {recipe_id}: enUS name {recipe_row.get('Name_Lang_enUS')!r} != crafted name {crafted.get('name')!r}"
                        )
                    locale_row = self.item_locales.get(crafted_id)
                    if locale_row is not None and recipe_row.get("Name_Lang_esES") != locale_row.get("Name"):
                        self.fail(
                            f"mastery recipe {recipe_id}: esES name {recipe_row.get('Name_Lang_esES')!r} != locale name {locale_row.get('Name')!r}"
                        )
                sla = self.slas_by_spell.get(recipe_id)
                if sla is None:
                    self.fail(f"mastery recipe {recipe_id}: missing SLA row")
                elif sla.get("MinSkillLineRank") != tier_rank:
                    self.fail(
                        f"mastery recipe {recipe_id}: SLA MinSkillLineRank={sla.get('MinSkillLineRank')!r}, expected {tier_rank}"
                    )
                pattern = self.items.get(pattern_id)
                if pattern is None:
                    self.fail(f"mastery {tier_name}: missing pattern item {pattern_id}")
                else:
                    if pattern.get("class") != 9 or pattern.get("subclass") != self.recipe_item_subclass:
                        self.fail(f"mastery pattern {pattern_id}: expected class 9 subclass {self.recipe_item_subclass}")
                    expected_pattern = {
                        "Flags": 64, "bonding": 1, "RequiredSkill": skill_line, "RequiredSkillRank": tier_rank,
                        "spellid_1": int(self.spec.get("recipe_item_use_spell", 483)),
                        "spelltrigger_1": 0, "spellid_2": recipe_id, "spelltrigger_2": int(self.spec.get("recipe_item_learn_trigger", 6)),
                        "spellcharges_2": 0, "BuyPrice": 0, "RequiredReputationFaction": 0, "RequiredReputationRank": 0,
                        "ItemLevel": tier_ilvl,
                    }
                    for column, expected_value in expected_pattern.items():
                        if pattern.get(column) != expected_value:
                            self.fail(
                                f"mastery pattern {pattern_id}: {column}={pattern.get(column)!r}, expected {expected_value}"
                            )
                    if crafted is not None and pattern.get("name") != prefix_en + str(crafted.get("name")):
                        self.fail(
                            f"mastery pattern {pattern_id}: enUS name {pattern.get('name')!r} != {prefix_en + str(crafted.get('name'))!r}"
                        )
                    pattern_locale = self.item_locales.get(pattern_id)
                    crafted_locale = self.item_locales.get(crafted_id)
                    if pattern_locale is not None and crafted_locale is not None:
                        if pattern_locale.get("Name") != prefix_es + str(crafted_locale.get("Name")):
                            self.fail(
                                f"mastery pattern {pattern_id}: esES name {pattern_locale.get('Name')!r} != {prefix_es + str(crafted_locale.get('Name'))!r}"
                            )
                    if not str(pattern.get("description", "")).startswith("Teaches you how to "):
                        self.fail(f"mastery pattern {pattern_id}: missing English teaching description")
                    if pattern_locale is not None and not str(pattern_locale.get("Description", "")).startswith("Te enseña a "):
                        self.fail(f"mastery pattern {pattern_id}: missing Spanish teaching description")

            quest_item = self.items.get(quest_item_id)
            if quest_item is None:
                self.fail(f"mastery {tier_name}: missing quest item {quest_item_id}")
            else:
                expected_qi = {
                    "class": 12, "bonding": 1, "maxcount": 1, "SellPrice": 0,
                    "DisenchantID": 0, "RequiredDisenchantSkill": -1,
                }
                for column, expected_value in expected_qi.items():
                    if quest_item.get(column) != expected_value:
                        self.fail(
                            f"mastery quest item {quest_item_id}: {column}={quest_item.get(column)!r}, expected {expected_value}"
                        )

            loot_rows = [
                row for row in self.table_rows.get("creature_loot_template", [])
                if row.get("Entry") == boss_id and row.get("Item") == quest_item_id
            ]
            if len(loot_rows) != 1:
                self.fail(
                    f"mastery {tier_name}: expected exactly one loot row ({boss_id}, {quest_item_id}), got {len(loot_rows)}"
                )
            else:
                loot = loot_rows[0]
                expected_loot = {
                    "Reference": 0, "Chance": 100, "QuestRequired": 0, "LootMode": 1,
                    "GroupId": 0, "MinCount": 1, "MaxCount": 1,
                }
                for column, expected_value in expected_loot.items():
                    actual = loot.get(column)
                    if column == "Chance":
                        if float(actual or 0) != float(expected_value):
                            self.fail(f"mastery loot ({boss_id}, {quest_item_id}): Chance={actual!r}, expected {expected_value}")
                    elif actual != expected_value:
                        self.fail(f"mastery loot ({boss_id}, {quest_item_id}): {column}={actual!r}, expected {expected_value}")

        # --- master NPC template/model/locale/spawn ---
        template_rows = [r for r in self.table_rows.get("creature_template", []) if r.get("entry") == master_entry]
        if len(template_rows) != 1:
            self.fail(f"mastery master NPC {master_entry}: expected 1 creature_template row, got {len(template_rows)}")
        else:
            npc = template_rows[0]
            if npc.get("name") != master.get("name_en"):
                self.fail(f"mastery master NPC {master_entry}: name={npc.get('name')!r}, expected {master.get('name_en')!r}")
            if npc.get("subname") != master.get("title_en"):
                self.fail(f"mastery master NPC {master_entry}: subname={npc.get('subname')!r}, expected {master.get('title_en')!r}")
            if npc.get("faction") != 35:
                self.fail(f"mastery master NPC {master_entry}: faction={npc.get('faction')!r}, expected 35")
            if not isinstance(npc.get("npcflag"), int) or not (npc["npcflag"] & 2):
                self.fail(f"mastery master NPC {master_entry}: npcflag={npc.get('npcflag')!r} lacks questgiver bit 2")
            if not isinstance(npc.get("unit_flags"), int) or not (npc["unit_flags"] & 2):
                self.fail(f"mastery master NPC {master_entry}: unit_flags={npc.get('unit_flags')!r} lacks non-attackable bit 2")
        model_rows = [
            r for r in self.table_rows.get("creature_template_model", [])
            if r.get("CreatureID") == master_entry
        ]
        if len(model_rows) != 1 or model_rows[0].get("CreatureDisplayID") != display_id:
            self.fail(f"mastery master NPC {master_entry}: expected model row display {display_id}")
        display_dbc = self.load_dbc("CreatureDisplayInfo.dbc")
        if display_dbc is not None and display_id not in self._dbc_map_cache.get("CreatureDisplayInfo.dbc", {}):
            self.fail(f"mastery master display ID {display_id} is not present in CreatureDisplayInfo.dbc")
        locale_rows = [
            r for r in self.table_rows.get("creature_template_locale", [])
            if r.get("entry") == master_entry and r.get("locale") == "esES"
        ]
        if len(locale_rows) != 1:
            self.fail(f"mastery master NPC {master_entry}: expected 1 esES locale row")
        else:
            if locale_rows[0].get("Name") != master.get("name_es"):
                self.fail(f"mastery master locale name {locale_rows[0].get('Name')!r} != {master.get('name_es')!r}")
            if locale_rows[0].get("Title") != master.get("title_es"):
                self.fail(f"mastery master locale title {locale_rows[0].get('Title')!r} != {master.get('title_es')!r}")
        spawn_rows = [r for r in self.table_rows.get("creature", []) if r.get("guid") == master_guid]
        if len(spawn_rows) != 1:
            self.fail(f"mastery master spawn guid {master_guid}: expected 1 creature row, got {len(spawn_rows)}")
        else:
            spawn = spawn_rows[0]
            if spawn.get("id") != master_entry:
                self.fail(f"mastery master spawn guid {master_guid}: id={spawn.get('id')!r}, expected {master_entry}")
            if spawn.get("map") != master_map:
                self.fail(f"mastery master spawn guid {master_guid}: map={spawn.get('map')!r}, expected {master_map}")
            for key, column in (("x", "position_x"), ("y", "position_y"), ("z", "position_z"), ("o", "orientation")):
                try:
                    if abs(float(spawn.get(column)) - float(master[key])) > 0.01:
                        self.fail(f"mastery master spawn {column}={spawn.get(column)!r} != {master[key]!r}")
                except (TypeError, ValueError):
                    self.fail(f"mastery master spawn {column}={spawn.get(column)!r} is not numeric")
            if spawn.get("spawnMask") != 1 or spawn.get("phaseMask") != 1:
                self.fail(f"mastery master spawn guid {master_guid}: spawnMask/phaseMask must be 1/1")

        # --- optional mechanic contracts (procs, use spells, enchantments) ---
        def _has_spell(sid: int, label: str) -> Mapping[str, Any] | None:
            row = self.spells.get(sid)
            if row is None:
                self.fail(f"mastery {label}: missing spell_dbc row {sid}")
            return row

        weapon_procs = mastery.get("weapon_procs", {})
        if isinstance(weapon_procs, Mapping):
            for tier_name, cfg in weapon_procs.items():
                if not isinstance(cfg, Mapping):
                    continue
                item_id = int(cfg["item"])
                spell_id = int(cfg["spell"])
                item = self.items.get(item_id)
                if item is not None:
                    if item.get("spellid_1") != spell_id or item.get("spelltrigger_1") != 2:
                        self.fail(f"mastery weapon proc {item_id}: expected spell {spell_id} with trigger 2")
                    if abs(float(item.get("spellppmRate_1", 0)) - float(cfg["ppm"])) > 1e-6:
                        self.fail(f"mastery weapon proc {item_id}: ppm={item.get('spellppmRate_1')!r}, expected {cfg['ppm']}")
                    if item.get("spellcharges_1") != -1:
                        self.fail(f"mastery weapon proc {item_id}: spellcharges_1={item.get('spellcharges_1')!r}, expected -1")
                spell = _has_spell(spell_id, f"weapon proc {spell_id}")
                if spell is not None:
                    if spell.get("Effect_1") != 2:
                        self.fail(f"mastery weapon proc spell {spell_id}: Effect_1={spell.get('Effect_1')!r}, expected 2")
                    if (int(spell.get("EffectBasePoints_1", 0)) & 0xFFFFFFFF) != ((int(cfg["damage"]) - 1) & 0xFFFFFFFF):
                        self.fail(
                            f"mastery weapon proc spell {spell_id}: EffectBasePoints_1={spell.get('EffectBasePoints_1')!r}, expected {int(cfg['damage']) - 1}"
                        )
                    if spell.get("EffectDieSides_1") != 1:
                        self.fail(f"mastery weapon proc spell {spell_id}: EffectDieSides_1 must be 1")
                    if spell.get("SchoolMask") != 4:
                        self.fail(f"mastery weapon proc spell {spell_id}: SchoolMask={spell.get('SchoolMask')!r}, expected 4 (Fire)")

        item_use = mastery.get("item_use_spells", {})
        if isinstance(item_use, Mapping):
            for tier_name, raw_cfg in item_use.items():
                cfg = raw_cfg if isinstance(raw_cfg, Mapping) else {"spell": raw_cfg}
                spell_id = int(cfg["spell"])
                item_id = int(tiers[tier_name]["crafted_item"])
                item = self.items.get(item_id)
                if item is not None:
                    if item.get("spellid_1") != spell_id or item.get("spelltrigger_1") != 0:
                        self.fail(f"mastery item {item_id}: expected use spell {spell_id} with trigger 0")
                    if item.get("spellcharges_1") != -1:
                        self.fail(f"mastery item {item_id}: spellcharges_1={item.get('spellcharges_1')!r}, expected -1")
                    if "cooldown_ms" in cfg and item.get("spellcooldown_1") != int(cfg["cooldown_ms"]):
                        self.fail(
                            f"mastery item {item_id}: spellcooldown_1={item.get('spellcooldown_1')!r}, expected {cfg['cooldown_ms']}"
                        )
                _has_spell(spell_id, f"item use spell {spell_id}")

        proc_items = mastery.get("proc_items", {})
        if isinstance(proc_items, Mapping):
            for tier_name, cfg in proc_items.items():
                if not isinstance(cfg, Mapping):
                    continue
                item_id = int(cfg["item"])
                spell_id = int(cfg["spell"])
                trigger_spell = int(cfg["trigger_spell"])
                item = self.items.get(item_id)
                if item is not None and (item.get("spellid_1") != spell_id or item.get("spelltrigger_1") != 1):
                    self.fail(f"mastery proc item {item_id}: expected equipped spell {spell_id} with trigger 1")
                spell = _has_spell(spell_id, f"proc aura {spell_id}")
                if spell is not None:
                    expected_fields = {
                        "Effect_1": 6, "EffectAura_1": 42, "EffectTriggerSpell_1": trigger_spell,
                        "ProcChance": int(cfg["proc_chance"]), "RecoveryTime": int(cfg["recovery_ms"]),
                        "DurationIndex": 21, "ProcTypeMask": int(cfg.get("proc_type_mask", -1)),
                    }
                    for column, expected_value in expected_fields.items():
                        if spell.get(column) != expected_value:
                            self.fail(
                                f"mastery proc aura {spell_id}: {column}={spell.get(column)!r}, expected {expected_value}"
                            )
                trigger_row = _has_spell(trigger_spell, f"trigger spell {trigger_spell}")
                if trigger_row is not None:
                    for column, expected_value in cfg.get("trigger_expect", {}).items():
                        actual = trigger_row.get(column)
                        if isinstance(expected_value, int) and isinstance(actual, int):
                            if (actual & 0xFFFFFFFF) != (expected_value & 0xFFFFFFFF):
                                self.fail(
                                    f"mastery trigger spell {trigger_spell}: {column}={actual!r}, expected {expected_value}"
                                )
                        elif actual != expected_value:
                            self.fail(
                                f"mastery trigger spell {trigger_spell}: {column}={actual!r}, expected {expected_value}"
                            )

        enchantments = mastery.get("enchantments", {})
        if isinstance(enchantments, Mapping):
            enchant_rows = {
                row.get("ID"): row for row in self.table_rows.get("spellitemenchantment_dbc", [])
            }
            for tier_name, cfg in enchantments.items():
                if not isinstance(cfg, Mapping):
                    continue
                item_id = int(cfg["item"])
                use_spell = int(cfg["use_spell"])
                enchant_id = int(cfg["enchantment"])
                effects = cfg.get("effects", [])
                item = self.items.get(item_id)
                if item is None:
                    self.fail(f"mastery enchantment item {item_id}: missing item")
                else:
                    if item.get("class") != 0 or item.get("subclass") != 6:
                        self.fail(f"mastery enchantment item {item_id}: expected class 0 subclass 6")
                    if item.get("bonding") != 1:
                        self.fail(f"mastery enchantment item {item_id}: expected bonding=1")
                    if item.get("spellid_1") != use_spell or item.get("spelltrigger_1") != 0:
                        self.fail(f"mastery enchantment item {item_id}: expected use spell {use_spell} trigger 0")
                    if item.get("RequiredLevel") != int(tiers[tier_name]["level"]):
                        self.fail(
                            f"mastery enchantment item {item_id}: RequiredLevel={item.get('RequiredLevel')!r}, expected {tiers[tier_name]['level']}"
                        )
                use_row = _has_spell(use_spell, f"enchantment use spell {use_spell}")
                if use_row is not None:
                    expected_use = {
                        "Effect_1": int(cfg["effect"]), "Effect_2": 0, "Effect_3": 0,
                        "EffectMiscValue_1": enchant_id, "EquippedItemClass": 2,
                        "EquippedItemSubclass": int(cfg.get("equipped_item_subclass", 0)),
                        "EffectItemType_1": 0,
                    }
                    for column, expected_value in expected_use.items():
                        actual = use_row.get(column)
                        if isinstance(expected_value, int) and isinstance(actual, int):
                            if (actual & 0xFFFFFFFF) != (expected_value & 0xFFFFFFFF):
                                self.fail(
                                    f"mastery enchantment use spell {use_spell}: {column}={actual!r}, expected {expected_value}"
                                )
                        elif actual != expected_value:
                            self.fail(
                                f"mastery enchantment use spell {use_spell}: {column}={actual!r}, expected {expected_value}"
                            )
                enchant_row = enchant_rows.get(enchant_id)
                if enchant_row is None:
                    self.fail(f"mastery enchantment {enchant_id}: missing spellitemenchantment_dbc row")
                    continue
                for index in range(1, 4):
                    if index <= len(effects):
                        stat, value = effects[index - 1]
                        expected = {
                            f"Effect_{index}": 5, f"EffectArg_{index}": stat,
                            f"EffectPointsMin_{index}": value, f"EffectPointsMax_{index}": value,
                        }
                    else:
                        expected = {
                            f"Effect_{index}": 0, f"EffectArg_{index}": 0,
                            f"EffectPointsMin_{index}": 0, f"EffectPointsMax_{index}": 0,
                        }
                    for column, expected_value in expected.items():
                        if enchant_row.get(column) != expected_value:
                            self.fail(
                                f"mastery enchantment {enchant_id}: {column}={enchant_row.get(column)!r}, expected {expected_value}"
                            )
                for column, expected_value in {
                    "Flags": int(cfg["flags"]), "MinLevel": int(cfg["min_level"]),
                    "Charges": 0, "Condition_Id": 0, "RequiredSkillID": 0, "RequiredSkillRank": 0,
                }.items():
                    if enchant_row.get(column) != expected_value:
                        self.fail(
                            f"mastery enchantment {enchant_id}: {column}={enchant_row.get(column)!r}, expected {expected_value}"
                        )

        spell_groups = mastery.get("spell_groups", {})
        if isinstance(spell_groups, Mapping):
            item_use = mastery.get("item_use_spells", {})
            for tier_name, expected_groups in spell_groups.items():
                cfg = item_use.get(tier_name, {}) if isinstance(item_use, Mapping) else {}
                if isinstance(cfg, Mapping):
                    use_spell = int(cfg.get("spell", 0))
                else:
                    use_spell = int(cfg)
                actual_groups = {
                    row.get("id") for row in self.table_rows.get("spell_group", [])
                    if row.get("spell_id") == use_spell
                }
                if actual_groups != {int(v) for v in expected_groups}:
                    self.fail(
                        f"mastery spell_group rows for spell {use_spell}: {sorted(actual_groups)} != expected {sorted(expected_groups)}"
                    )

        self.summary["mastery_recipe_spells"] = len(self.mastery_recipe_ids)

    def _fill_summary(self) -> None:
        self.summary.update(
            {
                "new_items": len(self.items),
                "new_item_locales": len(self.item_locales),
                "new_spells": len(self.spells),
                "recipe_spells": len(self.recipe_ids),
                "skilllineability_rows": len(
                    self.table_rows.get("skilllineability_dbc", [])
                ),
                "enchantment_rows": len(
                    self.table_rows.get("spellitemenchantment_dbc", [])
                ),
                "trainer_rows": len(self.table_rows.get("trainer_spell", [])),
            }
        )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--spec",
        required=True,
        help="path to profession feature JSON spec",
    )
    parser.add_argument(
        "--repo-root",
        default=str(REPO_ROOT_DEFAULT),
        help="repository root (defaults to this checkout)",
    )
    parser.add_argument("--json", action="store_true", help="emit JSON")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    repo_root = Path(args.repo_root).resolve()
    spec_path = Path(args.spec)
    if not spec_path.is_absolute():
        candidate = repo_root / spec_path
        spec_path = candidate if candidate.exists() else spec_path.resolve()
    try:
        validator = ProfessionValidator(repo_root, spec_path)
        validator.run()
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        if args.json:
            print(
                json.dumps(
                    {"valid": False, "spec": str(spec_path), "error": str(exc)},
                    indent=2,
                    ensure_ascii=False,
                )
            )
        else:
            print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    payload = {
        "spec": str(spec_path),
        "feature": validator.spec.get("feature"),
        "valid": not validator.failures,
        "summary": validator.summary,
        "failure_count": len(validator.failures),
        "failures": validator.failures,
    }
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        if payload["valid"]:
            print(f"OK {payload['feature']}: {validator.summary}")
        else:
            print(
                f"FAILED {payload['feature']}: {len(validator.failures)} issue(s)"
            )
            for failure in validator.failures:
                print(f"  - {failure}")
    return 0 if payload["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
