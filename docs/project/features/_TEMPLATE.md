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
- Character-database migrations and downtime requirements:
- Required module/core/upstream data or settings:

## DBC and client contract

| Asset / DBC | Records / rows | Server / client requirement | Evidence or deployment status |
|---|---|---|---|
| | | | |

- Locale coverage (enUS/esES/etc.):
- Visual/UI assets and archive/member expectations:
- What remains a human deployment or in-game check:

## Validation

List only checks actually performed; mark pending work explicitly.

- [ ] Toolkit/unit tests or static checks: `<command>` → `<result>`
- [ ] World SQL validation/application: `<command>` → `<result>`
- [ ] DEV/query checks: `<queries or evidence>`
- [ ] Client/DBC/archive checks: `<result>`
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
