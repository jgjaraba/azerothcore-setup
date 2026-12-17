# Features

One document per project feature whose behavior, ownership and contracts must
survive the original task.

Feature documents describe the durable design and implementation contract of
custom content. They are not task logs: progress, validation transcripts and
intermediate design iterations belong nowhere in this knowledge base.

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

Identifier ownership for these features is recorded in
[`../CUSTOM-IDENTIFIERS.md`](../CUSTOM-IDENTIFIERS.md); the module and database
context is in [`../components/`](../components/).
