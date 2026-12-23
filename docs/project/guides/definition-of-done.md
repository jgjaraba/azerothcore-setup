# Definition of Done

Use this checklist before closing a custom feature or behavior change. Not every
item applies to every change, but skipped items should be clearly inapplicable
or left as explicit pending validation—not silently omitted.

## Scope and ownership

- [ ] The owning feature document exists or was updated using
  [`../features/_TEMPLATE.md`](../features/_TEMPLATE.md), or a focused update
  to the relevant component/feature document records the behavior.
- [ ] The design contract states what is included, excluded and still
  unverified.
- [ ] The lowest-maintenance correct layer was chosen (configuration/data →
  SQL → module → core), or the deviation is justified.
- [ ] Unrelated user work and repositories outside the task were preserved.

## Identifiers

- [ ] [`ADR-0008`](../decisions/ADR-0008-custom-id-allocation-policy.md) was
  followed for every new namespace.
- [ ] A candidate block was checked and recorded in
  [`../CUSTOM-CONTENT.md`](../CUSTOM-CONTENT.md) before use; individual IDs,
  cross-domain overlaps and retired IDs are recorded accurately.
- [ ] External/module-owned IDs and modified existing records remain in their
  proper sections and were not reallocated as project IDs.
- [ ] Collision evidence from DBC/SQL/inventory/DEV (and module/upstream data
  where applicable) is noted; `NO EVIDENCE FOUND` was not treated as a
  reservation.

## Database and migrations

- [ ] World SQL changes are idempotent where required, use exact owned
  predicates and are registered in `manifest.txt` in dependency order.
- [ ] `data/sql/custom/db_characters/` migrations are separate from the world
  manifest; downtime and pre/post checks are documented.
- [ ] `scripts/apply-db-world.sh --validate` and required DEV applications were
  actually run, or their pending status is stated.
- [ ] The impact on existing data, reruns and manual edits was considered.

## DBC, client and cross-boundary contracts

- [ ] DBC changes were inspected/compared/cloned with the appropriate tooling
  (for example `scripts/dbc_tool.py`); any named layout matches the record size.
- [ ] Localized strings were verified in real 3.3.5a client DBC slots (enUS +0,
  esES +6 within each 16-slot block); SQL overlays duplicate Spanish into both
  the positional slot and the `*_Lang_esES` column; no locale text sits in
  unexpected DBC/SQL slots for new rows.
- [ ] Tracked `dbc/`, server DBC requirements, client patch members, SQL
  overlays and locale coverage stay aligned when the change crosses boundaries.
- [ ] Client patches were updated/validated with `scripts/mpq_tool.py`
  (`TABLE_OFFSET` lookup for every member including `(listfile)`, unchanged raw
  blocks preserved, matching locale patches byte-identical).
- [ ] Profession recipe features pass
  `scripts/agent/validate_profession_feature.py --spec <spec>` (counts, ID
  ranges, reagent coherence, trainers/SLA, disenchant tiers, overlays, rollback
  docs and client patch parity).
- [ ] Existing base rows modified by SQL have explicit rollback/restore notes
  (backup or inverse SQL) in the feature contract; deleting only new ID ranges
  is not treated as rollback.
- [ ] Deployment/parity limits are recorded; tracked assets are not presented
  as proof of an installed server copy or client MPQ.
- [ ] Core/module changes note rebuild, static-link and restart requirements.

## Verification and evidence

- [ ] Automated tests for tooling were run and passed, or their absence is
  explained.
- [ ] Relevant script validations, SQL checks and in-game acceptance checks are
  listed with actual results or marked pending.
- [ ] No build, test, deployment or in-game behavior is claimed without having
  been performed.
- [ ] Durable risks or trade-offs were added to
  [`../debt/REGISTER.md`](../debt/REGISTER.md) only when they satisfy that
  register's criteria.

## Documentation and handoff

- [ ] The owning feature/component document, player-facing catalogue (if
  visible to players) and aggregate identifier registry are updated.
- [ ] Indexes, relative links and anchors are valid; new docs are reachable
  from `docs/project/README.md`.
- [ ] `WORKFLOW.md` or `AGENTS.md` is updated if the process or tooling changed.
- [ ] The handoff states files changed, validation performed, pending human
  steps and the current branch/working-tree state.
- [ ] No commit or push was created; the project rule forbids both.
