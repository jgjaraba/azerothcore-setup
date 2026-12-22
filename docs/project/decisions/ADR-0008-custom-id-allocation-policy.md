# ADR-0008: Custom ID allocation policy

Status: Accepted  
Date: 2026-12-22

## Context

Project custom content has accumulated identifiers across several independent
namespaces: database tables, DBC records, spawn GUIDs and text/menu IDs. Some
numeric values overlap across namespaces intentionally, while other values are
owned by modules or upstream data. `DEBT-005` recorded that there was no
approved allocation, retirement or collision rule, so a new feature depended on
manual searches and could accidentally overwrite an existing row or consume a
reserved DBC record.

The aggregate registry in `docs/project/CUSTOM-CONTENT.md` documents observed
use, but it is not a global numeric reservation and does not define how future
blocks are chosen.

## Decision

1. **Namespaces are independent.** An `item_template` ID, `Spell.dbc` record,
   quest ID, creature spawn GUID and text ID are separate domains even when
   their numbers match. Collision checks are performed per namespace, not by
   making every number globally unique.

2. **Existing allocations are frozen.** Existing project IDs and their current
   scattered placement are not renumbered. Historical gaps are not free by
   default: a gap inside an existing cluster or DBC block must not be filled
   unless the owning feature explicitly extends its documented allocation.

3. **New allocations use contiguous, aligned blocks per namespace.** A new
   feature reserves one contiguous block in each namespace it needs. Unless a
   documented exception is justified for a low-cardinality namespace, the
   default block size and alignment are 100 IDs. The block starts at the next
   aligned boundary above the highest recorded project ID in that namespace and
   must have no evidence of occupation in tracked project SQL/DBC, reserved
   blocks, external module data, upstream data or DEV when those checks are
   available. A smaller block may be used only when recorded in the inventory.

4. **Reserve before use and record the block.** Before implementation, add the
   block to the `Bloques reservados` table in
   `docs/project/CUSTOM-CONTENT.md` with domain, inclusive range, owner/feature
   and status (`reserved`, `active` or `retired`). The unused tail remains
   reserved for the owning feature; another feature may not consume it.

5. **Retired IDs are never reused.** When an ID or block is retired, mark it
   `retired` in the inventory instead of deleting its history. Reusing a
   retired identifier requires a new explicit decision that explains and
   records the reason.

6. **External module ranges are not project blocks.** Values owned by modules
   or integrations remain in the external-identifiers section. A project
   feature may consume such a value only through the module contract; it may
   not reallocate it as project-owned content.

7. **Cross-boundary contracts change together.** An ID that crosses the
   database/server-DBC/client-patch boundary must be updated in the SQL,
   tracked DBC resources, client patches where applicable, feature contract,
   evidence table and client-asset documentation in the same change.

8. **The checker is advisory evidence, not a reservation.** Use
   `scripts/agent/check_custom_id.py` to inspect an ID/range and to suggest a
   candidate block:

   ```bash
   python3 scripts/agent/check_custom_id.py check --domain item_template --id 90050
   python3 scripts/agent/check_custom_id.py check --domain spell_dbc --range 90100-90199 --dev
   python3 scripts/agent/check_custom_id.py suggest --domain quest_template --size 100
   ```

   `NO EVIDENCE FOUND` does not prove availability, and finding no evidence in
   a historical gap does not authorize filling that gap: new IDs must come
   from a suggested and recorded block. A final collision check must include
   relevant module data, upstream data and, when reachable, the live DEV
   tables. Raw SQL/text mentions may belong to another namespace and are shown
   for review rather than treated as a namespace collision; DBC rows, inventory
   records (including external/module and modified-record tables), reserved
   blocks and DEV rows are the stronger occupancy evidence.

## Alternatives considered

### Globally unique numeric IDs across all namespaces

Rejected: it adds coordination cost without preventing real collisions, and
the existing project already has intentional cross-namespace overlaps (for
example item `90001` and spell `90001`).

### Allocate the next free integer ad hoc

Rejected: it can fill historical gaps that belong to an existing feature,
scatter related IDs and make later audits and collision checks unreliable.

### Reserve very large permanent ranges per feature

Rejected: broad reservations become stale, obscure actual ownership and make
the registry difficult to verify. Small aligned blocks keep ownership clear
while leaving room for a feature to grow.

## Consequences

### Positive

- New features have a predictable, documentable ID footprint per namespace.
- Existing IDs remain stable and historical intent is preserved.
- Collision checks become a repeatable command instead of a manual search.
- Cross-boundary contracts have one explicit place to record evidence.

### Negative / trade-offs

- Every new feature needs a small registry update for each namespace it touches.
- Blocks leave deliberate gaps and are not as dense as ad-hoc allocation.
- The checker cannot replace module/upstream/DEV verification and remains a
  developer tool rather than a global lock.

## References

- `docs/project/CUSTOM-CONTENT.md`
- `docs/project/debt/REGISTER.md` (`DEBT-005`)
- `docs/project/guides/adding-custom-content.md`
- `docs/project/guides/definition-of-done.md`
- `docs/project/features/_TEMPLATE.md`
- `docs/project/WORKFLOW.md`
- `scripts/agent/check_custom_id.py`
