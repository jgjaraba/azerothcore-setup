# Agent workflow and runbook

Use this file as the short operational entry point. It links to the canonical
documents instead of duplicating their contracts. Read
[`README.md`](README.md) and [`CUSTOM-CONTENT.md`](CUSTOM-CONTENT.md) before
changing custom content.

## Start of a task

1. Read `AGENTS.md` and the relevant document from the index in
   `docs/project/README.md`.
2. Inspect the live repositories and working trees (`git status`, current
   branch, installed modules/runtime). Do not assume a documented state is the
   current deployment.
3. Preserve unrelated changes. Do not create commits or push; the user owns
   branch and history operations.
4. Identify whether the change is database-only, module, core patch or
   client/DBC, and choose the least invasive correct layer.
5. For any new custom ID, follow
   [`ADR-0008`](decisions/ADR-0008-custom-id-allocation-policy.md) before
   editing SQL or DBC files.

## Tools quick reference

| Need | Command / document |
|---|---|
| Check an ID or suggest a block | `python3 scripts/agent/check_custom_id.py check --domain <domain> --id <id>` |
| Suggest an aligned block | `python3 scripts/agent/check_custom_id.py suggest --domain <domain> --size 100` |
| Inspect a DBC | `python3 scripts/dbc_tool.py` (`info`, `list`, `show`) |
| Compare two DBCs | `python3 scripts/dbc_tool.py compare <left> <right> [--ids ...]` |
| Clone DBC rows | `python3 scripts/dbc_tool.py clone <file> --ids ... --clone ... --output ...` |
| Inspect/validate/extract/update/compare MPQ | `python3 scripts/mpq_tool.py` (`info`, `list`, `validate`, `extract`, `update`, `compare`) |
| Validate a profession recipe feature | `python3 scripts/agent/validate_profession_feature.py --spec <spec>` |
| DBC locale slot/label helpers | `scripts/lib/dbc_locales.py` |
| Validate world SQL manifest | `scripts/apply-db-world.sh --validate` |
| Validate core patches | `scripts/apply-core-patches.sh --validate` |
| Run toolkit tests | `python3 -m unittest discover -s scripts/tests -v` |

`check_custom_id.py` is evidence-based: `NO EVIDENCE FOUND` is not a
reservation. Raw SQL/text mentions are shown for review and may belong to a
different namespace.

## Recipe: new custom feature or content

1. Read the feature area(s) in `components/` and any existing `features/`
   contract. Decide the namespaces the feature touches.
2. Run `check_custom_id.py suggest` and `check` for every namespace. Check
   installed module data and DEV when available; record the candidate block in
   `CUSTOM-CONTENT.md` (`Bloques reservados`) before implementation.
3. Write the feature contract in `docs/project/features/` from
   [`features/_TEMPLATE.md`](features/_TEMPLATE.md) (or update the owning
   document) with ownership, IDs, SQL/DBC dependencies, deployment and
   validation expectations.
4. Add or update SQL under `data/sql/custom/`; keep statements idempotent and
   update `data/sql/custom/db_world/manifest.txt` in dependency order.
5. If the feature crosses into DBC/client, update the tracked DBC resources and
   client patch contract. See [`components/client-assets.md`](components/client-assets.md)
   and [`guides/dbc-toolkit.md`](guides/dbc-toolkit.md).
6. Update the player-facing catalogue and technical identifier tables in
   `CUSTOM-CONTENT.md`, plus `components/custom-world-sql.md` for new SQL
   behavior/order.
7. Run the validation appropriate to the layer and record only checks actually
   performed. Do not claim deployment or in-game behavior without evidence.

## Recipe: world SQL-only change

1. Edit the file in `data/sql/custom/db_world/`.
2. If adding/removing a file, update `manifest.txt` in the same change and place
   it according to verified dependencies.
3. Run `scripts/apply-db-world.sh --validate`.
4. On DEV, apply the manifest twice when idempotency is expected, query the
   affected rows and inspect `worldserver` logs/behavior as described in the
   owning feature document.
5. Update `components/custom-world-sql.md` if install order, assumptions or
   verification changed; update `CUSTOM-CONTENT.md` if IDs/content changed.

## Recipe: character-database migration

Character migrations live outside the world manifest and are not applied by
`apply-db-world.sh`. For a migration such as
`data/sql/custom/db_characters/paladin_retribution_crusader_strike.sql`:

1. Read the feature contract and SQL header.
2. Stop the relevant worldserver and keep affected characters offline.
3. Apply the migration to `acore_characters` manually.
4. Run the documented pre/post checks and resolve failures before starting the
   new worldserver.

## Recipe: profession recipes or temporary enhancements

1. Read [`reference/profession-recipe-contract.md`](reference/profession-recipe-contract.md)
   and the relevant feature contract.
2. Verify the skill line and trainer IDs from live DEV/module data; record them
   in a spec under `scripts/agent/profession_specs/` and record reserved ID
   blocks in `CUSTOM-CONTENT.md`.
3. Generate coordinated SQL/DBC changes; keep existing-row adjustments in a
   separate absolute-update SQL file with rollback/restore documentation.
4. Apply the locale rules with `scripts/lib/dbc_locales.py`: tracked DBC files
   use real slots (enUS +0, esES +6); SQL overlays duplicate Spanish into the
   positional slot and the `*_Lang_esES` column (+9).
5. Update client patches with `scripts/mpq_tool.py update`; run `validate` on all
   four archives and `compare --byte-identical --fail-on-diff` on locale patches.
6. Run `scripts/agent/validate_profession_feature.py --spec <spec>`,
   `scripts/apply-db-world.sh --validate`, then apply twice in DEV and complete
   the in-game acceptance matrix in `enUS` and `esES`.

## Recipe: DBC or client-asset change

1. Check the ID namespace and the server/client contract in
   `components/client-assets.md` and the relevant ADR.
2. Inspect/clone/compare with `scripts/dbc_tool.py`; use the guide
   [`guides/dbc-toolkit.md`](guides/dbc-toolkit.md) for examples and layout
   limits, and `scripts/lib/dbc_locales.py` for locale field positions.
3. Keep tracked `dbc/`, server/client DBC requirements, `client_patches/` and
   SQL overlay tables aligned according to the feature contract. Rebuild/edit
   archives only with `scripts/mpq_tool.py` (`TABLE_OFFSET` hash start,
   unchanged raw blocks/hash slots preserved) and validate all members,
   including `(listfile)`.
4. Validate the DBC/archive contents and record whether actual client/server
   deployment was verified or remains a human step.
5. Update `components/client-assets.md`, the feature contract and
   `CUSTOM-CONTENT.md` IDs/evidence in the same change.

## Recipe: core source patch

1. Follow [`decisions/ADR-0003-core-source-patches.md`](decisions/ADR-0003-core-source-patches.md).
2. Keep core patches under `patches/core/`, update `patches/core/manifest.txt`
   and its README, and run `scripts/apply-core-patches.sh --validate`.
3. Remember that static modules/core changes require a compatible rebuild and
   restart; a database reload alone is not enough.

## Recipe: documentation-only change

1. Update the owning document first; avoid creating a new document when an
   existing subject owner can be updated.
2. Check relative links and anchors, the project index in `README.md`, and any
   feature/inventory references affected by the change.
3. Keep player-facing content in Spanish in `CUSTOM-CONTENT.md`; keep technical
   contracts and evidence labels consistent with `README.md`.

## Before finishing

Complete [`guides/definition-of-done.md`](guides/definition-of-done.md) and
include any inapplicable or pending items in the handoff.

- [ ] No unrelated changes were reverted or overwritten.
- [ ] New IDs are within a recorded block/range and collision checks are noted.
- [ ] SQL manifest and relevant scripts/docs are updated.
- [ ] DBC/SQL/client contracts are aligned if the change crosses boundaries.
- [ ] Tests or validations actually run are listed; unperformed steps are
      labelled as pending.
- [ ] No commit or push was created.

## Where to look

| Subject | Canonical document |
|---|---|
| Content catalogue, IDs, reserved blocks and collision rules | [`CUSTOM-CONTENT.md`](CUSTOM-CONTENT.md) |
| ID policy | [`decisions/ADR-0008-custom-id-allocation-policy.md`](decisions/ADR-0008-custom-id-allocation-policy.md) |
| Feature contracts | [`features/README.md`](features/README.md) |
| Feature template | [`features/_TEMPLATE.md`](features/_TEMPLATE.md) |
| Completion checklist | [`guides/definition-of-done.md`](guides/definition-of-done.md) |
| World SQL order and rerun behavior | [`components/custom-world-sql.md`](components/custom-world-sql.md) |
| DBC/client/assets contract | [`components/client-assets.md`](components/client-assets.md) |
| Modules and compatibility | [`components/modules.md`](components/modules.md) |
| Risks and decisions | [`debt/REGISTER.md`](debt/REGISTER.md), [`decisions/README.md`](decisions/README.md) |
