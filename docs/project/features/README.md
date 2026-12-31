# Features

One document per project feature whose behavior, ownership and contracts must
survive the original task.

Feature documents describe the durable design and implementation contract of
custom content. They are not task logs: progress, validation transcripts and
intermediate design iterations belong nowhere in this knowledge base.

Start new feature documents from [`_TEMPLATE.md`](_TEMPLATE.md) and complete
the [`Definition of Done`](../guides/definition-of-done.md) before closing.
Existing feature documents remain valid as written; normalise them only when
their subject changes.

Current features:

- [`forsaken-paladin-class-quests.md`](forsaken-paladin-class-quests.md) — the
  Undead Paladin class-quest chains, their item/DBC contract and their loot
  conditions.
- [`orc-mage-troll-warlock.md`](orc-mage-troll-warlock.md) — the Orc Mage and
  Troll Warlock playable combinations and the reuse of the existing class
  quests.
- [`cata-race-class-combos.md`](cata-race-class-combos.md) — the Blood Elf
  Warrior, Night Elf Mage, Draenei Rogue, Tauren Priest, and Gnome Hunter
  playable combinations and the Dwarf Hunter quest extension for Gnomes.
- [`glyph-of-magical-rend.md`](glyph-of-magical-rend.md) — the Warrior minor
  glyph that lets Rend affect bleed-immune creature types, its Inscription
  290 recipe, identifiers, DBC/client contract and core patch.
- [`paladin-crusader-strike-rework.md`](paladin-crusader-strike-rework.md) —
  baseline level-6 Crusader Strike, the replacement Improved Crusader Strike
  Retribution talent, its stacking Holy-vulnerability debuff and module.
- [`gear-vendors.md`](gear-vendors.md) — raid and dungeon Dark Rider vendors,
  currencies, catalogues, loot rules and placement validation.
- [`classic-blacksmithing-1-300.md`](classic-blacksmithing-1-300.md) —
  classic Blacksmithing 1–300 recipes, 20 skill-300 endgame
  reputation/boss plans (P1–P6 item-level ladder), existing item/recipe
  adjustments, temporary enhancements and their SQL/DBC/client contract.
- [`classic-jewelry-1-300.md`](classic-jewelry-1-300.md) — classic Jewelry
  1–300 recipes, 21 design recipes, existing item/recipe adjustments,
  Molten Core boss recipe drops, one-of-six epic ring category and their
  SQL/DBC/client contract.
- [`classic-leatherworking-1-300.md`](classic-leatherworking-1-300.md) —
  classic Leatherworking 1–300 recipes, 25 pattern recipes and 15-piece P1–P6
  endgame epic ladder, permanent leg reinforcements, existing item/recipe
  adjustments and their SQL/DBC/client contract.
- [`classic-tailoring-1-300.md`](classic-tailoring-1-300.md) — classic
  Tailoring 1–300 recipes, profession bags, permanent leg spellthreads, 28
  pattern recipes and 15-piece P1–P6 BoE endgame epic ladder, existing
  item/recipe adjustments and their SQL/DBC/client contract.
- [`classic-alchemy-1-300.md`](classic-alchemy-1-300.md) — classic Alchemy
  1–300 recipes, native elixir/flask/potion mechanics, 18 formula items,
  existing recipe/effect/skill adjustments and their SQL/DBC/client contract.
- [`classic-engineering-1-300.md`](classic-engineering-1-300.md) — classic
  Engineering 1–300 recipes, Goblin/Gnomish specialization trainers and
  schematics, bomb/filter/trinket/scope/automaton mechanics, existing
  recipe/cooldown adjustments and their SQL/DBC/client contract.
- [`classic-enchanting-1-300.md`](classic-enchanting-1-300.md) — classic
  Enchanting 1–300 enchantments, scrolls and formula items, recovery routes,
  existing recipe/enchantment/SLA adjustments and their SQL/DBC/client
  contract.

Player-facing summaries, aggregate identifier ownership and collision rules for
these features are recorded in [`../CUSTOM-CONTENT.md`](../CUSTOM-CONTENT.md);
the module and database context is in [`../components/`](../components/).
