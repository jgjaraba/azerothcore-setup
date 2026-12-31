# Contrato reutilizable de recetas de profesión

Referencia técnica para futuras features de profesiones (Cocina, Ingeniería,
Sastrería, etc.) en AzerothCore 3.3.5a. Resume el modelo de datos, las reglas
de localización DBC/SQL, el contrato de parches MPQ y el validador reutilizable.
Las features de referencia implementadas son
[`../features/classic-blacksmithing-1-300.md`](../features/classic-blacksmithing-1-300.md),
[`../features/classic-jewelry-1-300.md`](../features/classic-jewelry-1-300.md),
[`../features/classic-leatherworking-1-300.md`](../features/classic-leatherworking-1-300.md),
[`../features/classic-tailoring-1-300.md`](../features/classic-tailoring-1-300.md),
[`../features/classic-alchemy-1-300.md`](../features/classic-alchemy-1-300.md),
[`../features/classic-engineering-1-300.md`](../features/classic-engineering-1-300.md)
y [`../features/classic-enchanting-1-300.md`](../features/classic-enchanting-1-300.md)
(recetas de vendedor y de botín, objetos de diseño/patrón/esquema/fórmula,
material de botín, bolsas de profesión, calidad 4, categoría de límite de
objeto, mejoras permanentes de pierna, miras de arma a distancia con uno o
varios efectos, recetas de encantamiento con efecto `53` y pergaminos de
vitela, auras ocultas de escuela, instructores de especialización con
`ReqAbility1`, consumibles con `spell_group`, efectos de uso/aura y
actualizaciones existentes de `skilllineability_dbc`, `trainer_spell` e
`item_template`).

## 1. Datos que debe declarar cada feature

Cada feature de profesión se describe con un spec JSON versionado en
`scripts/agent/profession_specs/<feature>.json` y se valida con:

```bash
python3 scripts/agent/validate_profession_feature.py \
  --spec scripts/agent/profession_specs/<feature>.json
```

El spec declara como mínimo:

- `feature` y `feature_doc`;
- `skill_line_id` y `trainer_ids` (instructores exactos que enseñan las recetas);
- `ranges` por tabla/DBC: `item_template`, `item_template_locale`, `item_dbc`,
  `spell_dbc`, `skilllineability_dbc` y, si aplica,
  `spellitemenchantment_dbc`; cada rango admite `[inicio, fin]` o una lista de
  rangos `[[inicio, fin], ...]` cuando la feature usa bloques no contiguos;
- `recipe_spell_range` y `recipe_effect` (`24` = crear objeto), y
  opcionalmente `extra_recipe_spell_ranges` (lista de rangos `[inicio,
  fin]` para nuevas recetas que no son contiguas al bloque original, p. ej.
  cuando hechizos de uso/aura ocupan el hueco intermedio);
- `sql.new_content`, `manifest`, `dbc_dir` y `client_patches`;
- `expected_counts`, y si se ajustan filas existentes,
  `existing_updates` con el SQL, recuento esperado y columnas permitidas;
- opcionales para recetas no enseñadas por instructor y contenido adicional:
  `recipe_item_range` o `recipe_item_ranges` (varios tramos no contiguos),
  `material_ids`, `trainer_recipe_range` o
  `trainer_recipe_ranges` (varios tramos contiguos para conjuntos no
  contiguos), `trainer_recipe_sets` (mapa `trainer_id -> [[inicio, fin], ...]`
  para repartir las recetas por plantilla de instructor de forma no
  cartesiana; sustituye a `trainer_recipe_range(s)` y debe cubrir exactamente
  `trainer_ids`), `recipe_item_subclass` (por defecto `10`; Peletería usa `1`,
  Sastrería `2` e Ingeniería `3`), `recipe_item_binding_overrides` (mapa
  `id -> bonding` para excepciones de patrones de vendedor comerciables
  `binding=0` frente al `1` por defecto; los patrones de botín siempre son
  `binding=0`),
  `classic_skill_cap` (techo de `TrivialSkillLineRankHigh` para no conceder
  puntos de habilidad más allá del límite clásico, p. ej. `300`) y
  `classic_skill_thresholds` (`[low_offset, high_offset]`; p. ej. `[10, 30]`
  o `[15, 45]` para Encantamiento, aplicados con `Low = min(minimum + low,
  High - 1)` y `High = min(minimum + high, classic_skill_cap)`),
  `vendor_recipes` (ítem de diseño, vendedores, facción, rango y precio),
  `recipe_drops` (receta → diseño, jefes que lo sueltan y `chance` en la banda
  obligatoria 30–50 %; sin condiciones de botín), `loot_drops`
  y `extra_tables` (`npc_vendor`, `creature_loot_template`,
  `creature_template`, `creature_template_model`, `spell_script_names`);
- restricciones opcionales validadas por el spec:
  `trainer_required_abilities` (mapa `trainer_id -> ReqAbility1`; por defecto
  `0`; el validador exige `ReqAbility2`/`ReqAbility3` a cero),
  `unique_equipped_item_ids`, `skill_required_item_ids`,
  `limit_category_items`, `container_items` (ID de bolsa → `slots`,
  `bag_family`, `subclass` y opcionalmente `bonding`, por defecto `2`),
  `permanent_enhancements` (ID de consumible → `use_spell`, `enchantment`,
  lista `effects` de pares `[stat, value]`, `required_level` y
  `native_base_level`), `scope_enchantments` (ID de consumible → `use_spell`,
  `enchantment`, `stat`, `value`, `required_level`,
  `equipped_item_class`, `equipped_item_subclass`, `flags`), y
  `recipe_item_use_spell`/`recipe_item_learn_trigger`;
- **maestría de nivelación (`mastery`, opcional):** mapa con `tiers.t1`/`tiers.t2`
  (`level`, `skill`, `item_level`, `recipe_spell`, `crafted_item`, `pattern_item`,
  `quest_item`, `quest`, `boss`), `breadcrumb_quest`, `breadcrumb_trainers` y
  `master` (`entry`, `guid`, `map`, `x`, `y`, `z`, `o`, `display_id`, `name_en`,
  `name_es`, `title_en`, `title_es`). Cada tramo puede declarar además
  `display_id` opcional en su opción primaria y una lista `alternatives` de
  opciones con `recipe_spell`, `crafted_item`, `pattern_item` y `display_id`
  opcional (como máximo 4 opciones por tramo, porque las misiones entregan todos
  los patrones como recompensas fijas `RewardItem1..4`, cantidad 1, sin
  `RewardChoiceItemID*`). Todos los hechizos de receta deben entrar en
  `recipe_spell_range`/`extra_recipe_spell_ranges` con `Effect_1=24` (incluso en
  Encantamiento, donde el resto de recetas sigue siendo `recipe_style=enchanting`),
  todos los patrones en `recipe_item_ranges` (clase 9, `Flags=64`, `bonding=1`,
  `RequiredSkillRank=150/225`), los objetos de misión en `item_template` fuera de
  `produced_item_ids`, y los drops al 100 % en `loot_drops` (con `Chance=100`,
  `MinCount=1`, `MaxCount=1`, `Reference=0`, `QuestRequired=0`, `LootMode=1`).
  El validador comprueba cada alternativa, el `display_id` contra
  `ItemDisplayInfo.dbc` cuando está presente, que la misión de tramo conceda
  exactamente el conjunto completo de patrones de ese tramo y que no haya
  recompensas de elección. Claves opcionales verificadas por el validador:
  `weapon_procs`, `item_use_spells`, `proc_items`, `enchantments` y
  `spell_groups`; `extra_tables` debe declarar las tablas de maestro
  (`creature_template`, `creature_template_model`, `creature_template_locale`,
  `creature`), quest (`quest_template`, `quest_template_addon`,
  `quest_template_locale`, `quest_request_items`, `quest_offer_reward` y sus
  locales, `creature_queststarter`, `creature_questender`) y `loot_drops`; los
  dos entrenadores de breadcrumb se habilitan con dos `UPDATE creature_template
  SET npcflag = <absoluto> WHERE entry = <id>` en el SQL de actualizaciones
  existentes. Los objetos fabricados de maestría son BoP y quedan explícitamente
  exentos de `require_boe_crafted_equipment`; el validador comprueba además
  `RequiredSkillID`/`RequiredSkillPoints` en `quest_template_addon` (no en
  `quest_template`, donde viven `MinLevel` y los textos), la cadena `PrevQuestID`,
  las relaciones de questgiver y la semántica de los efectos nativos.

Ejemplo mínimo:

```json
{
  "feature": "Synthetic profession feature",
  "feature_doc": "docs/project/features/synthetic.md",
  "skill_line_id": 164,
  "trainer_ids": [616, 617, 618],
  "ranges": {
    "item_template": [92200, 92200],
    "item_template_locale": [92200, 92200],
    "item_dbc": [92200, 92200],
    "spell_dbc": [90200, 90200],
    "skilllineability_dbc": [30200, 30200]
  },
  "recipe_spell_range": [90200, 90200],
  "recipe_effect": 24,
  "sql": {"new_content": "data/sql/custom/db_world/synthetic.sql"},
  "manifest": "data/sql/custom/db_world/manifest.txt",
  "dbc_dir": "dbc",
  "client_patches": {
    "root": ["client_patches/regular_client/patch-Z.mpq"],
    "locale": ["client_patches/patch-enUS-Z.mpq", "client_patches/patch-esES-Z.mpq"]
  },
  "expected_counts": {
    "item_template": 1,
    "item_template_locale": 1,
    "item_dbc": 1,
    "spell_dbc": 1,
    "skilllineability_dbc": 1,
    "trainer_spell": 3
  }
}
```

## 2. Modelo de datos

- **Receta:** cada hechizo de `recipe_spell_range` existe en `spell_dbc` y
  `Spell.dbc`. En el estilo por defecto (`recipe_style` ausente o
  `create_item`) tiene `Effect_1 = 24` y `EffectItemType_1 = <ID de objeto>`; el
  mapeo receta→objeto debe ser biyectivo con el rango `item_template`.
- **Recetas de encantamiento (`recipe_style: "enchanting"`, `recipe_effect:
  53`):** cada receta nueva aplica un `SpellItemEnchantment` propio
  (`EffectMiscValue_1` en el rango `spellitemenchantment_dbc`) y apunta
  `EffectItemType_1` a un pergamino del rango `scroll_item_range` (clase `0`,
  subclase `6`, `bonding=0`, `RequiredSkill=0`, `spellid_1` = receta). El spec
  declara `enchanting_recipes[spell_id]` con `enchantment`, `scroll_item`,
  `skill`, `totem_category` (vara rúnica `6`–`10` por tramo), `base_level`,
  máscaras de objetivo, `effects`, `reagents` y nombres en ambos idiomas; el
  validador comprueba efecto `53`, `EffectMiscValueB_1` (`14` armadura, `15`
  arma), reaccionantes, niveles, máscaras, vara y filas de encantamiento. Las fórmulas (`recipe_item_range`) pueden
  enseñar recetas nuevas o hechizos existentes declarados en
  `existing_formula_spells` (`spell_id -> RequiredSkillRank`); para efectos
  clásicos ajustados se declaran clones privados en
  `existing_enchantment_clones` con `enchantment`, `effects`, `base_level` y
  nombres, y las recetas nuevas pueden necesitar hechizos auxiliares ocultos
  (`auxiliary_spells`, p. ej. auras de escuela) fuera de `recipe_spell_range`.
  Los pergaminos se crean sobre vitela mediante `EffectItemType_1`; `BaseLevel`
  impone el nivel mínimo nativo de la pieza (`RequiredLevel`, o `ItemLevel` si
  es 0) y para recetas de nivel 60 el proyecto usa `55` como aproximación a la
  regla de nivel 60 del libro. Las fórmulas de botín de Encantamiento son sin
  ligadura (`bonding=0`), sin condiciones de profesión y con `Flags=64` (sin
  `ITEM_FLAG_HIDE_UNUSABLE_RECIPE`) para que cualquier jugador vea y recoja el
  botín; las fórmulas de vendedor son BoP y también usan `Flags=64`.
- **Objeto:** `item_template` incluye todos los campos de contrato; el nombre
  `name` coincide con el nombre enUS de la receta y `item_template_locale`
  (`locale='esES'`) aporta el nombre en español. En Herrería, Peletería y
  Sastrería todos los objetos de equipo fabricados son BoE (`bonding=2`) y no
  exigen habilidad de profesión para equiparse (el validador lo comprueba con
  `require_boe_crafted_equipment`); Joyería (figurillas) e Ingeniería
  (gafas/abalorios) conservan sus excepciones BoP con requisito de habilidad
  documentadas en sus propias features. Los objetos de receta (patrones/
  diseños/esquemas/fórmulas) mantienen su vinculación propia (BoP de vendedor o
  sin ligadura de botín). `Item.dbc` y el overlay
  `item_dbc` deben coincidir con `item_template` en clase, subclase,
  `SoundOverrideSubclass`, `Material`, `displayid`, `InventoryType` y `sheath`.
- **Objetos de diseño y recetas de vendedor:** una receta no enseñada por
  instructor usa un objeto de diseño/patrón con clase `9`, la subclase de la
  profesión (`10` Joyería por defecto en el validador, `1` Peletería vía
  `recipe_item_subclass`), `spellid_1=483` (trigger `0`),
  `spellid_2=<receta>` (trigger `6`), `RequiredSkill=skill_line_id` y
  `RequiredSkillRank=MinSkillLineRank` de su SLA. Todos los ítems de receta son
  visibles para cualquier jugador y usan exactamente `Flags=64` (`PLAYERCAST`,
  sin `ITEM_FLAG_HIDE_UNUSABLE_RECIPE` `0x02000000`), comprobación aplicada por
  el validador. Los diseños/patrones de
  vendedor son BoP (`bonding=1`) por defecto; las excepciones comerciables
  (p. ej. `bonding=0`) se declaran en `recipe_item_binding_overrides`. Los
  nombres en español siguen el patrón base
  `Boceto: <nombre>`, `Patrón: <nombre>`, `Esquema: <nombre>` o
  `Fórmula: <nombre>`; los pergaminos de Encantamiento usan
  `Pergamino: <nombre>` en español y `Scroll of <nombre>` en inglés. El diseño debe
  existir en `item_template`, `item_template_locale`, `Item.dbc` y `item_dbc`,
  y sus filas `npc_vendor` deben ser el producto exacto ítem × lista de
  vendedores, con `RequiredReputationFaction`/`RequiredReputationRank` y
  `BuyPrice` coincidentes. Para recetas de especialización, el objeto de
  esquema puede llevar `requiredspell` de la habilidad de rama (p. ej.
  `20222` Goblin/`20219` Gnomo) para impedir que la otra rama lo aprenda; los
  abalorios de rama pueden usar el mismo campo para exigir la especialización
  nativa al equiparlos/usarlos.
- **Materiales de botín:** un material nuevo se declara en `material_ids`,
  tiene fila propia en `item_template`/DBC y, si se usa como requisito de
  receta, aparece como reagente contiguo en las recetas que lo consumen. Los
  drops propios se validan contra `creature_loot_template` mediante
  `loot_drops` (entrada, ítem, probabilidad y cantidades mínima/máxima). No se
  permite `DELETE` de filas base: los ficheros de contenido nuevo borran solo
  claves propias antes de insertar.
- **Recetas de botín:** una receta no enseñada por instructor puede obtenerse
  de jefes en lugar de venderse; se declara en `recipe_drops` (receta →
  `recipe_item`, lista `entries` de jefes, `chance`, `min_count`, `max_count`).
  El objeto de diseño/patrón es siempre **sin ligadura** (`bonding=0`), visible
  para todos (`Flags` sin `0x02000000`), no tiene facción/rango de reputación ni
  `BuyPrice`, y cada entrada debe tener su fila exacta en
  `creature_loot_template` (`Reference=0`, `QuestRequired=0`, `LootMode=1`).
  Las recetas de botín **no llevan filas `conditions`** (ni de profesión ni de
  especialización): cualquier jugador debe poder verlas y recogerlas; las
  restricciones para aprenderlas siguen en `RequiredSkill`/`RequiredSkillRank`
  y, para ramas, en `requiredspell` del objeto. La probabilidad `chance` de
  toda receta de botín debe estar entre 30 % y 50 % (banda obligatoria de todas
  las profesiones); el validador rechaza valores fuera de ese rango,
  `ITEM_FLAG_HIDE_UNUSABLE_RECIPE` y cualquier `conditions` de botín sobre la
  entrada del jefe. El spec debe declarar exactamente una de `vendor_recipes` o
  `recipe_drops` por receta no enseñada por instructor.
- **Restricciones de equipo nativas:** `unique_equipped_item_ids` exige
  `Flags & 0x80000`; `skill_required_item_ids` exige `RequiredSkill` de la
  línea y `RequiredSkillRank` del rango, con `bonding=1`; y
  `limit_category_items` enlaza objetos con una fila
  `itemlimitcategory_dbc`/`ItemLimitCategory.dbc` (`Quantity=1` para límites
  compartidos como “uno de seis”). La tabla y su overlay SQL usan el bloque
  de locale `Name` en el campo `1` (enUS `1`, esES cliente `7`, columna SQL
  etiquetada esES en offset `9` = campo `10`).
- **Materiales:** `Reagent_1..8` y `ReagentCount_1..8` deben estar contiguos
  desde 1, sin duplicados, con cantidad positiva para cada material y ambos
  valores a cero en los huecos restantes. El validador también exige al menos
  un material y coherencia DBC/SQL.
- **SkillLineAbility:** una fila `skilllineability_dbc` por receta con
  `SkillLine = skill_line_id`, `Spell = receta`, `MinSkillLineRank > 0` y
  `TrivialSkillLineRankHigh > TrivialSkillLineRankLow`; los IDs deben estar en
  el rango reservado y coincidir con `SkillLineAbility.dbc`. Con
  `classic_skill_cap` y `classic_skill_thresholds`, el validador exige además
  `High = min(MinSkillLineRank + high_offset, cap)` y
  `Low = min(MinSkillLineRank + low_offset, High - 1)`.
- **Instructores:** `trainer_spell` contiene exactamente las filas esperadas
  por `trainer_ids × recetas enseñadas por instructor`, con
  `ReqSkillLine = skill_line_id`, `ReqSkillRank = SLA.MinSkillLineRank`,
  `ReqAbility1` igual a `trainer_required_abilities[trainer_id]` (o `0` por
  defecto) y `MoneyCost > 0`. Sin `trainer_recipe_sets`, las recetas de instructor se
  expresan como un tramo (`trainer_recipe_range`) o varios tramos no contiguos
  (`trainer_recipe_ranges`) aplicados a todos los `trainer_ids`; con
  `trainer_recipe_sets`, cada `trainer_id` declara sus propios tramos (por
  ejemplo, reparto acumulativo por habilidad mínima del módulo
  `mod-individual-progression`).
- **Mejoras de objeto (opcional):** el hechizo de uso enlazado desde
  `item_template.spellid_1` puede usar:
  - `Effect_1 = 54` (`SPELL_EFFECT_ENCHANT_ITEM_TEMPORARY`) con
    `EffectMiscValue_1 = <ID de SpellItemEnchantment>`: ocupa el espacio
    temporal nativo (60 minutos por defecto sin core patch/módulo, por pieza);
  - `Effect_1 = 53` (`SPELL_EFFECT_ENCHANT_ITEM`) con
    `EffectMiscValue_1 = <ID de SpellItemEnchantment>` y
    `EquippedItemClass`/`EquippedItemSubclass`/`EquippedItemInvTypes` acotando
    la pieza objetivo: aplica un encantamiento permanente, consume una unidad
    y sustituye el encantamiento permanente previo del mismo espacio.
    `Effect_1..3` de `SpellItemEnchantment` admiten hasta tres estadísticas
    fijas (cada una con su `EffectArg_i`, `EffectPointsMin_i` y
    `EffectPointsMax_i`), como los hilos de piernas de Sastrería. El
    `RequiredLevel` del objeto consumible fija el nivel mínimo de personaje
    para usarlo; `Spell.dbc` `BaseLevel` es la comprobación nativa de nivel de
    prenda, pero el core compara con `RequiredLevel` de la prenda (o
    `ItemLevel` si es 0), por lo que no sirve para exigir un `ItemLevel`
    mínimo cuando la prenda tiene `RequiredLevel` distinto. Para ese caso,
    dejar `BaseLevel=0` y usar un spell script/módulo (con filas
    `spell_script_names`) que valide el `ItemLevel` real de la prenda antes de
    consumir el objeto. El campo `MinLevel`/`requiredLevel` de
    `SpellItemEnchantment` solo controla la aplicación de estadísticas en
    `Player::ApplyEnchantment`; no rechaza el lanzamiento. Los encantamientos
    permanentes de pierna nativos usan `Flags=1`
    (`ENCHANTMENT_CAN_SOULBOUND`) para ligar la prenda encantada.
  Cada fila nueva de `spellitemenchantment_dbc` debe estar referenciada por un
  hechizo de uso (`53` o `54`) y por al menos un objeto nuevo, y cada hechizo
  de uso nuevo debe estar referenciado por un objeto nuevo. Para miras de arma
  a distancia se usa efecto `53` con `EquippedItemClass=2`,
  `EquippedItemSubclass=262156` (armas a distancia) y una fila de
  `SpellItemEnchantment` con estadística fija (`Effect_1=5`,
  `EffectArg_1=20` índice de crítico a distancia, `EffectPointsMin/Max`,
  `Flags=1`, `MinLevel`); declararlas en `scope_enchantments` permite al
  validador comprobar clase/subclase `7/3`, `bonding=0`, `RequiredLevel`,
  `spellid_1`/trigger `0`, efecto `53` y campos del encantamiento.
- **Idempotencia:** el SQL de contenido nuevo es transaccional
  (`START TRANSACTION`/`COMMIT`) y cada `INSERT` de una tabla propia está
  precedido por un `DELETE` cuyas condiciones cubren todas las filas insertadas.
  El validador evalúa esas condiciones sobre cada fila.
- **Filas existentes:** van en un SQL separado de actualizaciones absolutas;
  no se usa `DELETE` sobre filas base. Los overlays `spell_dbc` (y
  `skilllineability_dbc` cuando se ajustan mínimos de receta) se siembran con
  `INSERT IGNORE` antes de su `UPDATE`; las columnas permitidas se limitan en
  el spec y el documento de feature declara el recuento afectado y cómo
  restaurar las filas base (backup o SQL inverso). Para actualizaciones de
  tablas no-DBC el validador admite `target_column`; `trainer_spell` exige la
  forma exacta `SpellId = <id> AND TrainerId IN (<trainer_ids>)` y comprueba
  que el conjunto de instructores coincide con el `trainer_ids` del spec (no
  acepta `TrainerId = ...`, `OR` ni predicados extra). `item_template` puede
  actualizar columnas acotadas como `spellid_1` o `RequiredSkillRank` en esas
  actualizaciones, sin `DELETE` y con rollback documentado.
- **Ajustes de efectos compartidos:** si un ajuste clásico cambia el efecto de
  un hechizo de uso base compartido por varios objetos/criaturas, no se muta la
  fila base: se crea un clon privado en el bloque reservado de `spell_dbc`, se
  repunta solo el `item_template.spellid_1` indicado y se copian al clon las
  pertenencias base de `spell_group` (p. ej. grupo `2` de elixires
  guardián). Las recetas de botín no se restringen con `conditions` ni
  `ITEM_FLAG_HIDE_UNUSABLE_RECIPE`: deben ser visibles y no ligadas; la
  restricción de aprendizaje se expresa en el propio objeto de receta
  (`RequiredSkill`/`RequiredSkillRank`/`requiredspell`).
- **Tablas extra:** `extra_tables` puede declarar tablas propias adicionales
  como `spell_group` (pertenencia nativa de elixires/frascos) o `npc_vendor` y
  `creature_loot_template`; sus filas también deben estar cubiertas por un
  `DELETE` anterior y contabilizadas en `expected_counts`.

- **Mecánicas nativas de maestría:** los procs de arma (opcionales; Herrería retiró sus armas `93100`–`93103` y procs `91202`/`91203`) usan `item_template.spelltrigger_1=2`
  y `spellppmRate_1` con un hechizo de daño directo (`Effect_1=2`); los procs de
  armadura usan `spelltrigger_1=1` con aura `EffectAura_1=42` (`PROC_TRIGGER_SPELL`),
  `ProcChance`, `RecoveryTime` como cooldown interno y un hechizo disparado (absorción
  `Aura_1=69`, `MiscValue_1=127`, o energizar `Effect_1=30`); los elixires/frascos usan
  `Aura_1=29` con `MiscValue=-1` para todos los atributos y `spell_group` 1/2 para la
  exclusividad nativa; los trinkets usan `spellcooldown_1` en el objeto; el aceite y
  el pergamino de Encantamiento usan efectos `54` y `53` con filas propias de
  `SpellItemEnchantment` (la segunda con `Flags=1`). Todo esto evita scripts de core.
- **Progresión endgame por fases:** para Herrería, Peletería y Sastrería, las
  piezas épicas de habilidad 300 siguen la escalera de `ItemLevel` y
  fuente/materiales de Peletería: 66 (P1 MC), 68 (P4 ZG), 72 (P5 AQ20), 74
  (P3 BWL), 78 (P5 AQ40) y 80 (P6 Naxxramas). Los objetos de nivel 80 de Naxx
  usan la Runa congelada (`22682`); los de AQ20 usan escarabajos disponibles en
  AQ20 (`20858`/`20865`) y los de AQ40 usan ídolos de la fase AQ (`20875`).
  No se introduce material de fabricación nuevo.

## 3. Localización DBC y SQL

En 3.3.5a el orden de los 16 slots de idioma del DBC **no coincide** con el
orden de las columnas etiquetadas `*_Lang_*` de las tablas `*_dbc` de
AzerothCore. Los slots reales verificados son:

| Bloque DBC | Inicio | enUS | esES cliente | Columna SQL etiquetada esES |
|---|---:|---:|---:|---:|
| `Spell.dbc` `Name` | 136 | 136 | **142** | 145 |
| `Spell.dbc` `NameSubtext` | 153 | 153 | **159** | 162 |
| `Spell.dbc` `Description` | 170 | 170 | **176** | 179 |
| `Spell.dbc` `AuraDescription` | 187 | 187 | **193** | 196 |
| `SpellItemEnchantment.dbc` `Name` | 14 | 14 | **20** | 23 |
| `ItemLimitCategory.dbc` `Name` | 1 | 1 | **7** | 10 |

Reglas:

1. En el DBC de cliente (`dbc/` y MPQ) escribir únicamente en los slots reales
   enUS (`+0`) y esES (`+6`); los demás slots del bloque localizado deben quedar
   vacíos en filas nuevas. El offset `+9` es una etiqueta SQL, no el slot esES
   del cliente.
2. En el overlay SQL (`spell_dbc`, `spellitemenchantment_dbc`) escribir el texto
   español **dos veces**: en la columna posicional del slot cliente (`+6`) y en
   la columna etiquetada `*_Lang_esES` (`+9`). Las filas existentes que ya
   funcionan en el proyecto siguen esta convención.
3. Usar `scripts/lib/dbc_locales.py` para constantes y lectura de strings; no
   asumir que el nombre de la columna SQL es el índice del DBC.
4. El validador comprueba DBC contra SQL campo a campo, que las filas nuevas no
   tengan texto en slots inesperados y que el texto español esté duplicado en
   las dos columnas SQL. Un fallo típico es que la receta aparezca en el
   instructor pero sin nombre/descripción en español.

## 4. Contrato MPQ

- `client_patches/regular_client/patch-Z.mpq` y
  `client_patches/hd_client/patch-Z.mpq` llevan los DBC no localizados de la
  feature (`Item.dbc`, `SkillLineAbility.dbc`, `SpellItemEnchantment.dbc` e
  `ItemLimitCategory.dbc` si aplica).
- `client_patches/patch-enUS-Z.mpq` y `client_patches/patch-esES-Z.mpq` llevan
  el `Spell.dbc` bilingüe canónico y deben permanecer **idénticos byte a byte**.
- Editar archivos con `scripts/mpq_tool.py update`, que usa
  `scripts/lib/mpq.py`:
  - la búsqueda/inserción en la tabla hash empieza en
    `hash(name, TABLE_OFFSET) % tamaño` con sondeo lineal; `HASH_A` sólo se
    guarda/compara en la entrada;
  - se preservan los bloques crudos de los miembros no modificados y sus
    posiciones hash si el tamaño de tabla no cambia;
  - se valida la lectura y búsqueda de todos los miembros, incluido
    `(listfile)`.
- Comprobar siempre:

```bash
python3 scripts/mpq_tool.py validate client_patches/regular_client/patch-Z.mpq \
  --expect-member DBFilesClient/Item.dbc
python3 scripts/mpq_tool.py compare \
  client_patches/patch-enUS-Z.mpq client_patches/patch-esES-Z.mpq \
  --byte-identical --fail-on-diff
```

No usar un script ad hoc que coloque hashes con `HASH_A` o que reconstruya
bloques de miembros sin cambios: provoca pérdida de contenido previo del
parche aunque `mpyq` pueda leerlo.

## 5. Desencantamiento

El validador replica el mapeo verificado para objetos nuevos de calidad 1–3:

- calidad 1 (y objetos no desencantables): `DisenchantID = 0`,
  `RequiredDisenchantSkill = -1`;
- calidad 2: nivel ≤ 15 → `tier = 1`, `req = 1`; si no,
  `tier = min(11, (ItemLevel - 16) // 5 + 2)`, `req = max(1, (tier - 2) * 25)`;
  `DisenchantID = tier + 20` si es arma (`class=2`) o escudo
  (`class=4, subclass=6`), o `tier` en armadura;
- calidad 3: escalones `≤17→(32,25)`, `≤25→(41,25)`, `≤30→(42,50)`,
  `≤35→(43,75)`, `≤40→(44,100)`, `≤45→(45,125)`, `≤50→(46,150)`,
  `≤55→(47,175)`, `≤60→(48,200)`, `>60→(48,225)`.

La calidad 4 verificada contra objetos base 3.3.5a para equipo normal
desencantable (armas, escudos, armadura, abalorios y anillos) de nivel de objeto
61–85 usa `DisenchantID=65` y `RequiredDisenchantSkill=225`; objetos con flags
de no desencantar pueden quedar legítimamente en `(0, -1)` dentro de esa banda
(por ejemplo, equipo JcJ). El validador aplica esa regla a calidad 4 de clase 2
o 4 en esa banda y devuelve `(0, -1)` fuera de ella; los objetos que no son
equipo (clase distinta de 2/4, como consumibles o materiales), los objetos de
diseño/patrón y los bienes de comercio deben mantener `DisenchantID=0` y
`RequiredDisenchantSkill=-1`. Si una feature futura cubre otra calidad o banda
no verificada, ampliar esta regla con evidencia en lugar de heredar el valor
del objeto modelo.

## 6. Instructor y línea de habilidad

Parejas verificadas en este repositorio (con `mod-individual-progression`;
su `data/sql/world/base/professions.sql` define `SET @TRAINER_ID := 600` y
reasigna los instructores clásicos a plantillas `6xx`, por lo que los IDs
upstream `58`/`59`/`60`, `61`/`62`/`63` y `72`/`73`/`74` no son los activos
cuando se usa el módulo):

- Herrería clásica: `SkillLine = 164`; plantillas del módulo `616`
  (Journeyman), `617` (Expert) y `618` (Artisan). Reparto acumulativo por
  habilidad mínima: `616` <=75, `617` <=150 y `618` todas las recetas clásicas
  (incluidas las propias de 215–300).
- Joyería clásica: `SkillLine = 755` e instructores `111`, `112` y `113`
  (IDs de la tabla `trainer`, no entradas de `creature_template`). El módulo no
  reasigna los instructores de Joyería; su SQL opcional de fases los oculta
  hasta TBC.
- Sastrería clásica: `SkillLine = 197`; plantillas del módulo `636`
  (Journeyman), `637` (Expert) y `638` (Artisan), con `108` como instructor de
  especialización Sombras que no debe mezclarse con las recetas comunes. El
  instructor de Ventormenta Lawrence Schneider (`1300`) está mapeado a `636`.
  Reparto acumulativo: `636` <=75, `637` <=150 y `638` todas las recetas
  clásicas. Los patrones de nivel 300 usan `subclass = 2` y los cuatro patrones
  de ciudades neutrales usan `bonding = 0` (comerciables) frente al `1` de los
  patrones de reputación.
- Alquimia clásica: `SkillLine = 171`; plantillas del módulo `611`
  (Journeyman), `612` (Expert) y `613` (Artisan). Reparto acumulativo: `611`
  <=75, `612` <=150 y `613` todas las recetas clásicas; las fórmulas de nivel
  300 no se colocan en instructores.
- Peletería clásica: `SkillLine = 165`; plantillas del módulo `631`
  (Journeyman), `632` (Expert) y `633` (Artisan); Akham (`16728`) está mapeado
  a `632`. Reparto acumulativo: `631` <=75, `632` <=150 y `633` todas las
  recetas clásicas. `105`/`106`/`107` son los instructores de especialización
  Dragonscale/Elemental/Tribal y no deben mezclarse con las recetas comunes.
- Ingeniería clásica: `SkillLine = 202`; recetas comunes en plantillas del
  módulo `626` (Journeyman, <=75), `627` (Expert, <=150) y `628` (Artisan,
  todas las comunes). Las seis recetas de especialización permanecen en las
  plantillas base `103` Goblin (`ReqAbility1=20222`) y `109` Gnomo
  (`ReqAbility1=20219`), con 3 recetas cada una y filas `trainer_spell` que
  declaran `trainer_required_abilities`. Los esquemas de nivel 300 usan
  `subclass=3`, `bonding=1` y `requiredspell` de rama cuando corresponde.
  Los diseños de reputación base verificados
  se venden en Alba Argenta (`529`) por `10856`/`10857`/`11536`, Hermandad del
  Torio (`59`) por `12944` y Círculo Cenarion (`609`) por vendedores de
  profesión de Cenarion Hold (para Joyería se usa `15179` Mishta; Peletería usa
  `15179` Mishta y `11557` Meilosh para Timbermaw `576`). Los rangos de
  reputación `Honorable=5`, `Reverenciado=6` y `Exaltado=7` se aplican en el
  ítem de diseño/patrón y el vendedor.

El `professions.sql` del módulo elimina y recrea todas las filas
`trainer_spell` de sus plantillas `6xx`; si se actualiza o reejecuta el módulo,
hay que reaplicar la SQL de la feature para recuperar sus recetas. Los paquetes
de features de profesiones deben usar `trainer_recipe_sets` cuando el módulo
reparta las recetas por tramos de habilidad por instructor (en lugar de asumir
el producto cartesiano de todos los instructores). Las plantillas de
especialización que el módulo no reasigna (p. ej. `103`/`109` de Ingeniería)
siguen existiendo en la base y pueden incluirse en `trainer_ids` junto a las
plantillas `6xx`; declarar sus habilidades requeridas en
`trainer_required_abilities`. Las recetas de botín deben ser visibles para
todos y no ligadas, sin `conditions`; para restringir el aprendizaje de una
rama, usar `requiredspell` del objeto de esquema (p. ej. `20222`/`20219`), no
condiciones de botín. Joyería usa `trainer_recipe_sets` acumulativos
(`111` <=75, `112` <=150, `113` todas) aunque sus IDs no sean `6xx`.

Para otra profesión, antes de reservar IDs o escribir el spec, consultar la
base DEV (`trainer_spell`, `creature_template`) y el `professions.sql` del
módulo (`mod-individual-progression`) correspondientes, registrar los
instructores y la línea exactos en el spec y en la evidencia de la feature. No
inferir los IDs de instructor por el nombre de la profesión.

## 7. Verificación y cierre

1. `python3 scripts/agent/check_custom_id.py suggest/check` y registrar bloques
   en [`../CUSTOM-CONTENT.md`](../CUSTOM-CONTENT.md).
2. Generar SQL, DBC y parches desde una fuente única; preservar contenido
   previo de `patch-Z.mpq`.
3. `python3 scripts/agent/validate_profession_feature.py --spec <spec>` → sin
   fallos.
4. `python3 scripts/mpq_tool.py validate ...` en los cuatro parches y
   `compare --byte-identical` entre parches de idioma.
5. `scripts/apply-db-world.sh --validate`, aplicar dos veces en DEV, desplegar
   DBC/MPQ y completar la matriz en juego en `enUS` y `esES` (instructor y
   vendedores de reputación, objetos de diseño, nombres/iconos, costes,
   materiales y drops de receta de jefes, fabricación, herramientas/armas,
   límites únicos/categorías, efectos temporales y duración). Sin esa prueba en vivo,
   la feature queda pendiente de validación humana.

Véase también [`../guides/dbc-toolkit.md`](../guides/dbc-toolkit.md),
[`../guides/adding-custom-content.md`](../guides/adding-custom-content.md) y
[`../guides/definition-of-done.md`](../guides/definition-of-done.md).
