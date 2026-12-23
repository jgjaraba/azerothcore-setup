# <Feature name>

Status: Proposed  
Owner: <project-owned feature / module / integration>

<!--
Replace placeholders and remove unused rows/sections. Describe durable behavior
and evidence, not task history, intermediate designs or chat decisions.
Use the completion checklist in ../guides/definition-of-done.md before closing.
-->

## Design contract

- What behavior is added or changed, from the player or server point of view?
- What invariants, limits, exclusions and compatibility constraints apply?
- What is explicitly **not** included?

## Ownership and files

Paths are relative to the repository root unless explicitly noted.

| Layer | Files / paths | Responsibility |
|---|---|---|
| World SQL | `data/sql/custom/db_world/...` | |
| Character SQL | `data/sql/custom/db_characters/...` | |
| Module / core patch | `modules/...`, `patches/core/...` | |
| DBC / client assets | `dbc/...`, `client_patches/...` | |
| Documentation | `docs/project/features/...`, `docs/project/CUSTOM-CONTENT.md` | |

## Identifier allocation

Follow [`../decisions/ADR-0008-custom-id-allocation-policy.md`](../decisions/ADR-0008-custom-id-allocation-policy.md).
Record each block in [`../CUSTOM-CONTENT.md`](../CUSTOM-CONTENT.md) before use.

| Namespace | Block / IDs | Status | Evidence / contract |
|---|---|---|---|
| `<item_template>` | `<start>`–`<end>` | reserved / active / retired | |

## Database contract

- World SQL files, dependency order and manifest position:
- Idempotency/rerun behavior:
- Existing base rows modified, allowed columns/tables and rollback/restore
  procedure (backup or inverse SQL; deleting new IDs alone is insufficient):
- Character-database migrations and downtime requirements:
- Required module/core/upstream data or settings:
- Profession spec (if applicable): `scripts/agent/profession_specs/<feature>.json`
  and `scripts/agent/validate_profession_feature.py --spec <spec>`

## DBC and client contract

| Asset / DBC | Records / rows | Server / client requirement | Evidence or deployment status |
|---|---|---|---|
| | | | |

- Locale coverage (enUS/esES/etc.): real client DBC slots (3.3.5a enUS +0,
  esES +6); SQL overlays duplicate Spanish into positional +6 and the
  `*_Lang_esES` column (+9); other new-row locale slots empty.
- Visual/UI assets and archive/member expectations (root patches non-locale
  DBCs; locale patches byte-identical bilingual `Spell.dbc`; hash lookup
  `TABLE_OFFSET`, unchanged blocks/hash slots preserved):
- What remains a human deployment or in-game check:

## Validation

List only checks actually performed; mark pending work explicitly.

- [ ] Toolkit/unit tests or static checks: `<command>` → `<result>`
- [ ] World SQL validation/application: `<command>` → `<result>`
- [ ] DEV/query checks: `<queries or evidence>`
- [ ] Client/DBC/archive checks: `<result>` (`scripts/mpq_tool.py validate`,
  `compare --byte-identical`, `validate_profession_feature.py`)
- [ ] In-game acceptance matrix: `<cases>` → `<performed or pending>`

## Deployment and update notes

- Required deployment order:
- Dependencies likely to drift after upstream/module updates:
- Removal/rollback notes:
- Evidence labels or known unresolved deployment gaps:

## Limitations / debt

- Known limitation, assumption or follow-up with an action trigger:
- Link to `../debt/REGISTER.md` if a durable risk is added:

## References

- Feature/component/adr links:
- Source SQL, DBC or patch paths:
