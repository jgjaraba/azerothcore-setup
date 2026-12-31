# AzerothCore project knowledge

This directory is the persistent knowledge base for the private AzerothCore
project. It is the durable memory of the work: it must remain useful to any
future agent or human regardless of session, model, tool or conversation.

Start here. Read this file, then read only the documents relevant to the task in
hand.

## Source-of-truth order

1. The live repositories and the live DEV environment for anything measurable —
   current branches, revisions, dirty files, installed module revisions,
   database contents, running processes, effective configuration, installed
   artifacts. Inspect them directly.
2. Durable project knowledge in this directory, including accepted ADRs.
3. The current task requirements.

If two sources disagree, investigate the discrepancy rather than assuming the
documentation is right. Conversation history is not a source of project state.

## What to store here

Store:

- verified project architecture;
- custom behaviour and custom-content design contracts;
- non-obvious AzerothCore, module and client findings;
- ID and range conventions;
- implementation conventions;
- important compatibility findings;
- reusable operational knowledge (`LEARNINGS.md`);
- architectural decisions (`decisions/`);
- known limitations and deliberate trade-offs (`debt/`).

Do not store:

- task progress or plans;
- temporary errors or an execution log;
- command transcripts;
- current Git status, branches or commit hashes;
- facts that any tool can trivially reconstruct.

Documentation is curated knowledge. If a document grows a chronology, it has
become a log and belongs somewhere else — or nowhere.

When durable information changes, update the document that already owns that
subject instead of adding a contradictory note elsewhere. Create a new document
only when the body of knowledge justifies it.

## Index

### Start here

| Document | Use it for |
|---|---|
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | Repository roles, the integration chain, reproducibility and operational boundaries |
| [`CUSTOM-CONTENT.md`](CUSTOM-CONTENT.md) | Player-facing custom-content catalogue and the evidence-backed aggregate identifier registry |
| [`WORKFLOW.md`](WORKFLOW.md) | Agent runbook: start-of-task checks and recipes for common changes |
| [`LEARNINGS.md`](LEARNINGS.md) | Verified gotchas, symptom → cause → check entries that are expensive to rediscover |

### Components

[`components/README.md`](components/README.md) — what belongs in a component
document and when to create one.

| Document | Covers |
|---|---|
| [`components/runtime.md`](components/runtime.md) | Build/install layout, configuration ownership, lifecycle scripts, deployment state |
| [`components/data-and-database.md`](components/data-and-database.md) | DEV database topology, the custom world SQL manifest and its install order |
| [`components/modules.md`](components/modules.md) | Installed module catalog, relationship index, per-module compatibility notes |
| [`components/playerbots-ecosystem.md`](components/playerbots-ecosystem.md) | The coordinated Playerbots / Individual Progression / Character Services / Dungeon Clear / MultiBot Bridge unit |
| [`components/custom-world-sql.md`](components/custom-world-sql.md) | Verified behavior of the project-owned world SQL, dependencies and update concerns |
| [`components/client-assets.md`](components/client-assets.md) | DBC resources, client MPQ patches, addons and the server/client data contract |

### Features

[`features/README.md`](features/README.md) — feature documents are design
contracts, not task logs. New feature documents start from
[`features/_TEMPLATE.md`](features/_TEMPLATE.md); completion is checked with
[`guides/definition-of-done.md`](guides/definition-of-done.md).

| Document | Covers |
|---|---|
| [`features/forsaken-paladin-class-quests.md`](features/forsaken-paladin-class-quests.md) | The Undead Paladin quest chains, item/DBC contract and loot conditions |
| [`features/orc-mage-troll-warlock.md`](features/orc-mage-troll-warlock.md) | Orc Mage and Troll Warlock creation data, outfits and quest extension |
| [`features/cata-race-class-combos.md`](features/cata-race-class-combos.md) | Five additional race/class combinations and the Gnome Hunter quest extension |
| [`features/glyph-of-magical-rend.md`](features/glyph-of-magical-rend.md) | The Warrior minor glyph, its Inscription recipe, DBC/client contract and core patch |
| [`features/paladin-crusader-strike-rework.md`](features/paladin-crusader-strike-rework.md) | Baseline Crusader Strike, Improved Crusader Strike and its module/character migration |
| [`features/gear-vendors.md`](features/gear-vendors.md) | Raid and dungeon Dark Rider vendors, currencies, catalogues, loot and placement validation |
| [`features/classic-blacksmithing-1-300.md`](features/classic-blacksmithing-1-300.md) | Classic Blacksmithing 1–300 recipes, 20 skill-300 endgame plans, item adjustments, temporary enhancements and DBC/client contract |
| [`features/classic-jewelry-1-300.md`](features/classic-jewelry-1-300.md) | Classic Jewelry 1–300 recipes, design items, item/recipe adjustments, Molten Core recipe drops, one-of-six category and DBC/client contract |
| [`features/classic-leatherworking-1-300.md`](features/classic-leatherworking-1-300.md) | Classic Leatherworking 1–300 recipes, 15-piece P1–P6 endgame epic ladder, pattern items, permanent leg reinforcements, item/recipe adjustments and DBC/client contract |
| [`features/classic-tailoring-1-300.md`](features/classic-tailoring-1-300.md) | Classic Tailoring 1–300 recipes, 15-piece BoE P1–P6 endgame epic ladder, bags, permanent leg spellthreads, pattern items, item/recipe adjustments and DBC/client contract |
| [`features/classic-alchemy-1-300.md`](features/classic-alchemy-1-300.md) | Classic Alchemy 1–300 recipes, consumable mechanics, formula items, existing recipe/effect/skill adjustments and DBC/client contract |
| [`features/classic-engineering-1-300.md`](features/classic-engineering-1-300.md) | Classic Engineering 1–300 recipes, specialization trainers/schematics, device/scope/automaton mechanics, existing recipe/cooldown adjustments and DBC/client contract |
| [`features/classic-enchanting-1-300.md`](features/classic-enchanting-1-300.md) | Classic Enchanting 1–300 enchantments, scrolls/formulas, recovery routes, existing recipe/enchantment/SLA adjustments and DBC/client contract |

### Guides and reference

| Document | Use it for |
|---|---|
| [`guides/README.md`](guides/README.md) | Index of reusable authoring checklists |
| [`guides/adding-custom-content.md`](guides/adding-custom-content.md) | Collision checks, adding a currency and creating an NPC/model safely |
| [`guides/dbc-toolkit.md`](guides/dbc-toolkit.md) | Inspecting, comparing and cloning WDBC files with `scripts/dbc_tool.py`, locale helpers, `mpq_tool.py` and the profession validator |
| [`guides/definition-of-done.md`](guides/definition-of-done.md) | Completion checklist for features and behavior changes |
| [`reference/README.md`](reference/README.md) | Index of detailed data catalogues supporting the knowledge base |
| [`reference/profession-recipe-contract.md`](reference/profession-recipe-contract.md) | Reusable profession recipe contract: data model, DBC locale slots, SQL overlays, MPQ rules and validator spec |
| [`reference/morphsummon-essence-sources.md`](reference/morphsummon-essence-sources.md) | Detailed MorphSummon essence `91001`–`91079` source catalogue |

### Decisions and risk

| Document | Use it for |
|---|---|
| [`decisions/README.md`](decisions/README.md) | How to write an ADR: naming, lifecycle, and when a decision deserves one |
| [`decisions/TEMPLATE.md`](decisions/TEMPLATE.md) | Starting point for a new ADR |
| [`debt/README.md`](debt/README.md) | When something belongs in the debt register |
| [`debt/REGISTER.md`](debt/REGISTER.md) | Known durable risks, each with an action trigger |

## Related material outside this directory

- `~/azerothcore-setup/patches/` — version-controlled core source patches
  (see `decisions/ADR-0003-core-source-patches.md`).
- `~/azerothcore-setup/client_patches/` and `dbc/` — tracked client patch
  archives and DBC resources (see `components/client-assets.md`).
- `~/azerothcore/AGENTS.md` and `~/azerothcore/.agents/` — upstream AzerothCore
  instructions, which remain authoritative for core conventions.

## Evidence vocabulary

Use these words when the distinction matters:

- **VERIFIED** — the umbrella term for anything established below. Say which
  kind of verification you mean when it matters.
- **TRACKED** — directly represented by version-controlled source, SQL,
  templates, scripts, or an accepted ADR. Does not prove deployment.
- **OBSERVED** — measured from the current checkout, build/install tree,
  effective runtime configuration, or DEV database. Does not prove intent,
  reproducibility, or gameplay correctness. Date it, because deployment drifts.
- **VALIDATED** — behavior demonstrated by a recorded build, test, or live-stack
  scenario against a stated baseline.
- **INFERRED** — strongly suggested by evidence but not directly established.
  State its basis; do not present it as project fact.
- **UNKNOWN** — an important fact not established by available evidence.
