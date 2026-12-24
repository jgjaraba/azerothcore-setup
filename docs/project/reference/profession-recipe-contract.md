# Contrato reutilizable de recetas de profesión

Referencia técnica para futuras features de profesiones (Cocina, Ingeniería,
Sastrería, etc.) en AzerothCore 3.3.5a. Resume el modelo de datos, las reglas
de localización DBC/SQL, el contrato de parches MPQ y el validador reutilizable.
Las features de referencia implementadas son
[`../features/classic-blacksmithing-1-300.md`](../features/classic-blacksmithing-1-300.md)
y [`../features/classic-jewelry-1-300.md`](../features/classic-jewelry-1-300.md)
(recetas de vendedor y de botín, objetos de diseño, material de botín,
calidad 4 y categoría de límite de objeto).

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
  `spellitemenchantment_dbc`;
- `recipe_spell_range` y `recipe_effect` (`24` = crear objeto);
- `sql.new_content`, `manifest`, `dbc_dir` y `client_patches`;
- `expected_counts`, y si se ajustan filas existentes,
  `existing_updates` con el SQL, recuento esperado y columnas permitidas;
- opcionales para recetas no enseñadas por instructor y contenido adicional:
  `recipe_item_range`, `material_ids`, `trainer_recipe_range`,
  `vendor_recipes` (ítem de diseño, vendedores, facción, rango y precio),
  `recipe_drops` (receta → diseño y jefes que lo sueltan), `loot_drops` y
  `extra_tables` (`npc_vendor`, `creature_loot_template`);
- restricciones opcionales validadas por el spec:
  `unique_equipped_item_ids`, `skill_required_item_ids`,
  `limit_category_items`, `recipe_item_use_spell` y
  `recipe_item_learn_trigger`.

Ejemplo mínimo:

```json
{
  "feature": "Synthetic profession feature",
  "feature_doc": "docs/project/features/synthetic.md",
  "skill_line_id": 164,
  "trainer_ids": [58, 59, 60],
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
  `Spell.dbc`, tiene `Effect_1 = 24` y `EffectItemType_1 = <ID de objeto>`. El
  mapeo receta→objeto debe ser biyectivo con el rango `item_template`.
- **Objeto:** `item_template` incluye todos los campos de contrato; el nombre
  `name` coincide con el nombre enUS de la receta y `item_template_locale`
  (`locale='esES'`) aporta el nombre en español. `Item.dbc` y el overlay
  `item_dbc` deben coincidir con `item_template` en clase, subclase,
  `SoundOverrideSubclass`, `Material`, `displayid`, `InventoryType` y `sheath`.
- **Objetos de diseño y recetas de vendedor:** una receta no enseñada por
  instructor usa un objeto de diseño BoP con clase `9`, subclase `10`,
  `spellid_1=483` (trigger `0`), `spellid_2=<receta>` (trigger `6`),
  `RequiredSkill=skill_line_id` y `RequiredSkillRank=MinSkillLineRank` de su
  SLA. Los nombres en español siguen el patrón base `Boceto: <nombre>`. El
  diseño debe existir en `item_template`, `item_template_locale`, `Item.dbc` y
  `item_dbc`, y sus filas `npc_vendor` deben ser el producto exacto ítem ×
  lista de vendedores, con `RequiredReputationFaction`/`RequiredReputationRank`
  y `BuyPrice` coincidentes.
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
  El objeto de diseño debe ser BoP, no tener facción/rango de reputación ni
  `BuyPrice`, y cada entrada debe tener su fila exacta en
  `creature_loot_template` (`Reference=0`, `QuestRequired=0`, `LootMode=1`).
  El spec debe declarar exactamente una de `vendor_recipes` o `recipe_drops`
  por receta no enseñada por instructor.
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
  el rango reservado y coincidir con `SkillLineAbility.dbc`.
- **Instructores:** `trainer_spell` contiene exactamente el producto
  `trainer_ids × recipe_spell_range`, con `ReqSkillLine = skill_line_id`,
  `ReqSkillRank = SLA.MinSkillLineRank` y `MoneyCost > 0`.
- **Mejoras temporales (opcional):** el hechizo de uso enlazado desde
  `item_template.spellid_1` usa `Effect_1 = 54`
  (`SPELL_EFFECT_ENCHANT_ITEM_TEMPORARY`) y
  `EffectMiscValue_1 = <ID de SpellItemEnchantment>`. Cada fila nueva de
  `spellitemenchantment_dbc` debe estar referenciada por un hechizo de uso y
  por al menos un objeto nuevo. Sin core patch ni módulo, la duración nativa es
  de 3600 segundos (60 minutos) y el slot temporal es por pieza.
- **Idempotencia:** el SQL de contenido nuevo es transaccional
  (`START TRANSACTION`/`COMMIT`) y cada `INSERT` de una tabla propia está
  precedido por un `DELETE` cuyas condiciones cubren todas las filas insertadas.
  El validador evalúa esas condiciones sobre cada fila.
- **Filas existentes:** van en un SQL separado de actualizaciones absolutas;
  no se usa `DELETE` sobre filas base. Los overlays `spell_dbc` existentes se
  siembran con `INSERT IGNORE` antes de su `UPDATE`, las columnas permitidas se
  limitan en el spec y el documento de feature declara el recuento afectado y
  cómo restaurar las filas base (backup o SQL inverso).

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

La calidad 4 verificada contra objetos base 3.3.5a para armadura/abalorios/
anillos normales desencantables de nivel de objeto 61–70 usa
`DisenchantID=65` y `RequiredDisenchantSkill=225`; objetos con flags de no
desencantar pueden quedar legítimamente en `(0, -1)` dentro de esa banda (por
ejemplo, equipo JcJ). El validador extiende esa regla para calidad 4 en esa
banda y devuelve `(0, -1)` fuera de ella; los objetos de diseño, materiales,
bienes de comercio y objetos no desencantables deben mantener
`DisenchantID=0` y `RequiredDisenchantSkill=-1`. Si una feature futura cubre
otra calidad o banda no verificada, ampliar esta regla con evidencia en lugar
de heredar el valor del objeto modelo.

## 6. Instructor y línea de habilidad

Parejas verificadas en este repositorio:

- Herrería clásica: `SkillLine = 164` e instructores `58`, `59` y `60`.
- Joyería clásica: `SkillLine = 755` e instructores `111`, `112` y `113`
  (IDs de la tabla `trainer`, no entradas de `creature_template`). Los diseños
  de reputación base verificados se venden en Alba Argenta (`529`) por
  `10856`/`10857`/`11536`, Hermandad del Torio (`59`) por `12944` y Círculo
  Cenarion (`609`) por vendedores de profesión de Cenarion Hold (para Joyería
  se usa `15179` Mishta). Los rangos de reputación `Honorable=5` y
  `Reverenciado=6` se aplican en el ítem de diseño y el vendedor.

Para otra profesión, antes de reservar IDs o escribir el spec, consultar la
base DEV (`trainer_spell`, `creature_template`) o los datos de módulo
correspondientes, registrar los instructores y la línea exactos en el spec y
en la evidencia de la feature. No inferir los IDs de instructor por el nombre
de la profesión.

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
