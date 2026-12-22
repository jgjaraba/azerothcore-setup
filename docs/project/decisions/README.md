# Architectural Decision Records

Use an ADR for decisions that should remain understandable after the original
task or conversation has disappeared.

Examples include:

- choosing database customization versus a module or core modification;
- assigning durable custom ID ranges;
- establishing compatibility or update policies;
- selecting a long-term integration strategy;
- intentionally accepting an architectural trade-off.

## Naming

Use:

`ADR-NNNN-short-description.md`

Example:

`ADR-0001-project-knowledge-lives-in-azerothcore-setup.md`

## Lifecycle

Recommended statuses:

- Proposed
- Accepted
- Superseded
- Deprecated

Do not silently rewrite historical decisions when the architecture changes.

Create a new ADR and mark the previous one as superseded.

## Current ADRs

| ADR | Decision |
|---|---|
| [`ADR-0001-project-control-plane.md`](ADR-0001-project-control-plane.md) | Keep durable project knowledge outside the AzerothCore upstream checkout |
| [`ADR-0002-custom-world-sql-manifest.md`](ADR-0002-custom-world-sql-manifest.md) | Custom world SQL manifest |
| [`ADR-0003-core-source-patches.md`](ADR-0003-core-source-patches.md) | Core source patches in `azerothcore-setup` |
| [`ADR-0004-player-owned-combo-points.md`](ADR-0004-player-owned-combo-points.md) | Player-owned combo points |
| [`ADR-0005-minimal-autonomous-harness.md`](ADR-0005-minimal-autonomous-harness.md) | Minimal autonomous agent harness with a curated knowledge base |
| [`ADR-0006-opencode-project-workspace.md`](ADR-0006-opencode-project-workspace.md) | Use `azerothcore-setup` as the OpenCode project workspace |
| [`ADR-0007-client-patch-consolidation.md`](ADR-0007-client-patch-consolidation.md) | Client patch consolidation decisions |
| [`ADR-0008-custom-id-allocation-policy.md`](ADR-0008-custom-id-allocation-policy.md) | Custom ID allocation, reserved blocks, retirement and collision rules |
