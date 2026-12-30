# Reference material

Detailed catalogues and data tables that support the knowledge base without
duplicating a feature contract.

| Document | Covers |
|---|---|
| [`profession-recipe-contract.md`](profession-recipe-contract.md) | Reusable contract for profession recipe features: data model, DBC locale slots versus SQL labels, MPQ patch rules, disenchant tiers and validator spec |
| [`morphsummon-essence-sources.md`](morphsummon-essence-sources.md) | MorphSummon appearance-unlock essences `91001`–`91079`, their loot families and verified acquisition sources |

Profession recipe features are validated with
`scripts/agent/validate_profession_feature.py`; the implemented reference is
[`../features/classic-blacksmithing-1-300.md`](../features/classic-blacksmithing-1-300.md),
with the consumable-variant reference in
[`../features/classic-alchemy-1-300.md`](../features/classic-alchemy-1-300.md).

MorphSummon is module-provided content. The player-facing summary and its
identifier ownership live in [`../CUSTOM-CONTENT.md`](../CUSTOM-CONTENT.md);
consult [`../components/modules.md`](../components/modules.md) for the module
relationship and compatibility boundary.
