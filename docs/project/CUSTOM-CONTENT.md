# Contenido custom e inventario de identificadores

**Revisión de fuentes versionadas:** 30 de diciembre de 2026.
**Ámbito:** contenido definido en este repositorio, sus contratos con DBC/cliente y los identificadores que consume o modifica. La base de conocimiento relacionada vive en [`docs/project/`](README.md).

> [!IMPORTANT]
> Este documento mezcla deliberadamente dos lecturas: un **catálogo para jugadores** y una **referencia técnica para agentes**. Un contenido descrito aquí está definido en el repositorio, pero no necesariamente desplegado o validado en partida. Las etiquetas de evidencia y el orden de fuentes están en [`README.md`](README.md#evidence-vocabulary). En esta revisión se inspeccionaron el árbol versionado y los DBC versionados; no se accedió a la base de datos DEV ni se ejecutaron pruebas en juego.

## Índice

- [Catálogo para jugadores](#catalogo-jugadores)
  - [Clases y razas](#clases-razas)
  - [Equipo, monedas y vendedores](#equipo-monedas)
  - [Transfiguración](#transfiguracion)
  - [Monturas y progresión](#monturas-progresion)
  - [Botín, economía y objetos](#botin-economia)
  - [Servicios, módulos y cliente](#servicios-modulos)
- [Referencia técnica para agentes](#referencia-tecnica)
  - [Reglas de lectura](#reglas-ids)
  - [Identificadores propios](#ids-propios)
  - [Bloques reservados](#bloques-reservados)
  - [Identificadores de módulos externos](#ids-externos)
  - [Registros existentes modificados](#registros-modificados)
  - [Solapamientos numéricos intencionados](#solapamientos)
  - [Huecos, reservas y política de asignación](#huecos-reservas)
  - [Procedimiento de colisión y alta](#procedimiento-alta)
  - [Mapa de propiedad documental](#mapa-documental)

<a id="catalogo-jugadores"></a>
## Catálogo para jugadores

### <a id="clases-razas"></a>🧙 Clases y razas

#### Nuevas combinaciones jugables

| Combinación | Inicio | Qué aporta |
|---|---|---|
| **Paladín Renegado** | Tirisfal: Camposanto y Brill | Combinación completa con instructores propios y dos cadenas de clase. |
| **Mago Orco** | Valley of Trials | Combinación jugable; las misiones de mago existentes se amplían al orco. |
| **Brujo Troll** | Valley of Trials | Combinación jugable; la cadena de brujo orca se amplía al troll. |
| **Guerrero Elfo de Sangre** | Sunstrider Isle | Combinación jugable con zona inicial y habilidades raciales normales. |
| **Mago Elfo de la Noche** | Shadowglen | Combinación jugable con zona inicial y habilidades raciales normales. |
| **Pícaro Draenei** | Ammen Vale | Combinación jugable con zona inicial y habilidades raciales normales. |
| **Sacerdote Tauren** | Camp Narache | Combinación jugable con zona inicial y habilidades raciales normales. |
| **Cazador Gnomo** | Coldridge Valley | Puede aprender armas de fuego y hachas; la cadena de doma de mascotas del cazador enano se amplía al gnomo. |

#### Paladín Renegado: cadenas de clase

- **Abraham West** (Brill) y **Pancratius Ward** (Camposanto) son los instructores de paladín propios.
- **Redención (nivel 12):** siete misiones (`91010`–`91016`) que recorren Tirisfal y terminan enseñando Redención. No requiere contenido de expansión.
- **Arma de Lordaeron (nivel 20):** cinco misiones (`91020`–`91024`) independientes de la anterior. Abraham West deriva a **Basil Frye** en Entrañas; se recuperan componentes de Agamand, los Putrepellejo, Thule Corvozarpa y los veladores del Sindicato de Durnholde. La recompensa final es **Vigilia de Lordaeron** (`92064`), una maza rara de dos manos.
- Los objetos de componente (`92060`–`92063`) son objetos de misión de calidad normal; el arma final es propia y está pensada para paladines Renegados.

#### Cambios de paladín

- **Golpe de cruzado** (`35395`) pasa a ser una habilidad básica de paladín aprendida en el entrenador a nivel 6.
- El talento de la rama de Reprensión que otorgaba Golpe de cruzado (`1823`) se convierte en **Golpe de cruzado mejorado** (`90060`): mientras esté activo, los golpes de Golpe de cruzado aplican un perjuicio (`90061`) que aumenta un 5 % el daño Sagrado recibido durante 10 segundos y se acumula hasta 2 veces.
- Requiere el módulo `mod-paladin-rework` y la migración de personajes asociada.

#### Cambios de guerrero

- **Furia enfilada / Single-Minded Fury** (`3000`): talento de un punto en el árbol de Furia. Mientras se empuñe un arma de una mano en cada mano, el daño físico infligido aumenta un 20 %. La condición la aplica `mod-warrior-rework`.
- **Especializaciones de arma generalizadas:** las ramas de especialización en hachas/armas de asta, mazas y espadas aceptan un conjunto más amplio de armas (hachas, mazas, espadas, armas de asta, bastones, armas de puño y dagas, de una y dos manos). Los nombres y efectos de talento se conservan.
- **Glifo de Desgarro mágico / Glyph of Magical Rend** (`90050`): glifo menor de guerrero. Con su aura activa, Desgarro también afecta a criaturas normalmente inmunes a sangrado (elementales, no muertos, mecánicos y otros tipos inmunes), sin abrir otras inmunidades. Receta de Inscripción a partir de 290 de habilidad: 1 Tinta etérea + 1 Pergamino grueso.

#### Cambios de brujo

- **Fragmentos de alma** (`6265`): se apilan de 10 en 10 y el límite de inventario sube de 32 a 40.

### <a id="equipo-monedas"></a>🎒 Equipo, monedas y vendedores

Los **Jinetes Oscuros / Dark Rider** son vendedores neutrales con modelo propio (`90100`) que canjean monedas obtenidas en contenido clásico por equipo de encuentros. Los catálogos reutilizan objetos existentes; las monedas sí son objetos propios.

#### Vendedores de bandas

| Banda | Moneda | Vendedor | Entradas | Precios en curios (según DBC) |
|---|---|---|---:|---|
| Núcleo de Magma | Curiosidad del Núcleo de Magma (`90002`) | `90200` | 118 | 10, 50 y 100 |
| Guarida de Alanegra | Curiosidad de la Guarida de Alanegra (`90003`) | `90201` | 129 | 5 y 10 |
| Templo de Ahn'Qiraj | Curiosidad de Ahn'Qiraj (`90004`) | `90202` | 72 | 10 y 50 |
| Naxxramas clásico | Curiosidad de Naxxramas (`90005`) | `90203` | 109 | 5, 10 y 50 |

**Total:** 428 entradas de venta. Las curiosidades caen al 100 % de jefes seleccionados: MC incluye 9 jefes y el cofre de Mayordomo Executus; BWL, 8 jefes; AQ40 reparte dos curiosidades por encuentro (y una por emperador); Naxxramas clásico usa 14 jefes y el cofre de los Cuatro Jinetes de Individual Progression. Los catálogos cubren equipo de jefes, raros y encuentros invocados, bolsas, recetas de drop y objetos especiales; no incluyen botín genérico de trash/mundo, objetos solo de misión, llaves, munición, materiales, recetas de vendedor ni tributo de Dire Maul.

#### Vendedores de mazmorras

Cada ruta o ala tiene su propia curiosidad (`90010`–`90035`), su vendedor (`90300`–`90325`) y su catálogo. El jefe final concede **1 curiosidad por jugador elegible** al 100 %. El precio normal es **2 curiosidades** por artículo; las Riendas del Destrero de la Muerte cuestan **10**.

| Ruta / ala | Jefe final | Moneda / vendedor | Entradas |
|---|---|---|---:|
| Sima Ígnea | Taragaman the Hungerer | `90010` / `90300` | 6 |
| Cuevas de los Lamentos | Mutanus the Devourer | `90011` / `90301` | 24 |
| Minas de la Muerte | Edwin VanCleef | `90012` / `90302` | 22 |
| Castillo de Colmillo Oscuro | Archmage Arugal | `90013` / `90303` | 22 |
| Cavernas de Brazanegra | Aku'mai | `90014` / `90304` | 16 |
| Mazmorras de Ventormenta | Bazil Thredd | `90015` / `90305` | 4 |
| Gnomeregan | Mekgineer Thermaplugg | `90016` / `90306` | 22 |
| Horado Rajacieno | Charlga Razorflank | `90017` / `90307` | 17 |
| Cementerio Escarlata | Bloodmage Thalnos | `90018` / `90308` | 16 |
| Biblioteca Escarlata | Arcanist Doan | `90019` / `90309` | 6 |
| Armería Escarlata | Herod | `90020` / `90310` | 4 |
| Catedral Escarlata | High Inquisitor Whitemane | `90021` / `90311` | 10 |
| Zahúrda Rajacieno | Amnennar the Coldbringer | `90022` / `90312` | 20 |
| Uldaman | Archaedas | `90023` / `90313` | 25 |
| Zul'Farrak | Chief Ukorz Sandscalp | `90024` / `90314` | 19 |
| Maraudon | Princess Theradras | `90025` / `90315` | 34 |
| Templo Sumergido | Shade of Eranikus | `90026` / `90316` | 39 |
| Profundidades de Roca Negra | Emperor Dagran Thaurissan | `90027` / `90317` | 132 |
| Cumbre de Roca Negra inferior | Overlord Wyrmthalak | `90028` / `90318` | 70 |
| Cumbre de Roca Negra superior | General Drakkisath | `90029` / `90319` | 78 |
| La Masacre Este | Alzzin the Wildshaper | `90030` / `90320` | 32 |
| La Masacre Oeste | Prince Tortheldrin | `90031` / `90321` | 44 |
| La Masacre Norte | King Gordok | `90032` / `90322` | 30 |
| Scholomance | Darkmaster Gandling | `90033` / `90323` | 107 |
| Stratholme: sector vivo | Balnazzar | `90034` / `90324` | 62 |
| Stratholme: sector no muerto | Baron Rivendare | `90035` / `90325` | 67 |

**Total:** 928 entradas que corresponden a **927 objetos distintos** (un objeto aparece en dos vendedores). Los vendedores están repartidos por mapas exteriores cerca de los accesos a las rutas; la validación visual de posiciones y el acceso con `.gm on` están descritos en [`features/gear-vendors.md`](features/gear-vendors.md).

#### ⚒️ Herrería clásica 1–300

- **112 recetas nuevas** de Herrería para habilidad 1–300 y nivel de uso 5–60, enseñadas por instructor sin especialización. Incluyen armas, escudos, malla, placas, auxiliares y **10 mejoras temporales**; cada receta fabrica una unidad.
- **20 recetas endgame de habilidad 300 (`BE01`–`BE20`):** 11 piezas de placas (todos los huecos de armadura), 3 escudos y 6 armas, calidad 4, nivel de objeto 66–80, nivel requerido 60 y BoE. La escalera de niveles replica el encuadre de fases de Peletería/Sastrería: 66 (P1), 68 (P4 ZG), 72 (P5 AQ20), 74 (P3 BWL), 78 (P5 AQ40) y 80 (P6 Naxxramas). Usan solo materiales base existentes (incluidos escarabajos de AQ20 en `BE05`/`BE08` y Runa congelada `22682` en `BE19`/`BE20`). **10 planos (`Planos: …`) se venden por reputación** (Thorium Brotherhood, Argent Dawn, Cenarion Circle, Hydraxian Waterlords y Zandalar Tribe; BoP) y **10 caen de jefes** de MC, BWL, AQ20 y AQ40 (sin ligadura, visibles para todos, sin `conditions` y con probabilidades independientes del 30–35 %, dentro de la banda 30–50 %; `BE18` cae solo de Vek'lor). No hay recetas de instructor nuevas.
- **104 recetas clásicas ajustadas** (76 cambian equipo, 98 cambian coste; 70 cambian ambos) y 155 revisadas se conservan sin cambios. Los ajustes conservan nombre, nivel de objeto, calidad, modelo, vinculación, requisitos y efectos existentes; solo actualizan estadísticas, daño, armadura, resistencias o materiales (el bloqueo solo se asigna a escudos nuevos).
- **Mejoras temporales:** `Remaches de cobre blando`, `Guarda de nudillos de cobre`, `Grapas de bronce dentadas`, `Contrapeso de marcha`, `Abrazadera de hierro frío`, `Espolón de acero templado`, `Broche de mitril bruñido`, `Placa de mitril estriada`, `Sello de torio imantado` y `Remache de corazón ígneo`. Duran **60 minutos** (las entradas de 30 min del libro de diseño se normalizan a 60 min), consumen una unidad, no sustituyen encantamientos permanentes y usan el espacio temporal de la pieza; las de arma compiten con venenos, piedras, aceites e imbuidos temporales, las de escudo solo actúan al bloquear con daño plano y la de velocidad no se acumula con otros aumentos pasivos. La regla de “solo una de estas diez por personaje” queda relajada: piezas distintas pueden llevar su propia mejora temporal y no se requiere módulo ni parche de core.
- **Contrato técnico, desviaciones y matriz de validación:** [`features/classic-blacksmithing-1-300.md`](features/classic-blacksmithing-1-300.md).

#### 💍 Joyería clásica 1–300

- **74 recetas nuevas** de Joyería para habilidad 1–300 y nivel de uso 5–60: 38 anillos, 30 collares y 6 figurillas/abalorios. **53** (`J001`–`J053`) se aprenden en los instructores estándar (`111`, `112`, `113`) por tramos acumulativos (12/21/53 recetas; 86 filas `trainer_spell`); **21** (`J054`–`J074`) se aprenden con **diseños** (`Boceto: …`): 15 diseños BoP se venden por reputación y 6 diseños épicos sin ligadura caen de jefes de Núcleo de Magma. Todos los diseños son visibles para cualquier jugador.
- **Vendedores de los diseños raros:** Alba Argenta Honorable (`J054`–`J059`, `J068`) y Reverenciado (`J060`–`J065`) en `10856`, `10857` y `11536`; Hermandad del Torio Honorable (`J066`) en `12944`; Círculo Cenarion Honorable (`J067`) en `15179` Mishta. Precio: 5 oros (`J054`–`J068`).
- **Diseños épicos (`J069`–`J074`):** caen al 35 % (1 unidad, sin ligadura) de **Lucifron** (`12118`), **Magmadar** (`11982`), **Gehennas** (`12259`), **Garr** (`12057`), **Shazzrah** (`12264`) y **Baron Geddon** (`12056`), respectivamente (normalizados desde el 100 % a la banda 30–50 %); no se venden ni exigen reputación.
- **47 recetas existentes ajustadas:** 28 objetos actualizan solo estadísticas fijas (19 cambian equipo y coste, 9 solo equipo) y 38 recetas actualizan solo materiales (19 cambian equipo y coste, 19 solo coste); 27 recetas revisadas quedan intactas. Los tres hechizos `Pendientes` del libro (`20956`, `21780`, `21793`) quedan excluidos.
- **Sin material nuevo:** no se añade ningún material de fabricación; las seis recetas épicas consumen los materiales del libro (incluidos sus dos núcleos). La restricción de fase de Nivel de Núcleo de Magma del libro de diseño no se implementa; no se añade parche de core ni módulo.
- **Restricciones:** anillos y collares se ligan al equipar; las figurillas se ligan al recoger, exigen Joyería `755` en el rango de la receta y son únicas equipadas; los anillos y figurillas son únicos equipados; los seis anillos épicos comparten una categoría de límite `ItemLimitCategory` `100` (`Burning Forge Rings` / `Anillos de la Forja Ardiente`) que permite solo uno equipado. Los anillos épicos pueden venderse, enviarse por correo y subastarse.
- **Contrato técnico, desviaciones y matriz de validación:** [`features/classic-jewelry-1-300.md`](features/classic-jewelry-1-300.md).

#### 🧵 Peletería clásica 1–300

- **77 recetas nuevas** de Peletería para habilidad 1–300 y nivel de uso 5–60: 69 piezas de equipo (cuero y malla) y **8 refuerzos permanentes para piernas**. **52** (`P001`–`P046` y `P067`–`P072`) se aprenden en las plantillas de instructor de `mod-individual-progression`: **`631` (Journeyman, hasta 75), `632` (Expert, hasta 150) y `633` (Artisan, todas)**; Akham (`16728`) queda cubierto en `632`. Las ramas de especialización Tribal, Elemental y Escamas de dragón y las alternativas clásicas de nivel 45 (`29964`, `29970`, `29971`) quedan intactas. Si se reejecuta `professions.sql` del módulo, hay que reaplicar la SQL de Peletería.
- **Patrones (`P047`–`P066` y `P073`–`P077`):** 25 recetas no enseñadas por instructor usan objetos de patrón (`Patrón: …`), visibles para cualquier jugador. 10 patrones BoP se venden por reputación (Timbermaw Honorable `P048`/`P073`; Cenarion Honorable `P053`/`P074` y Reverenciado `P061`; Alba Argenta Honorable `P054` y Exaltado `P065`/`P066`; Hermandad del Torio Reverenciado `P056`; Tribu Zandalar Reverenciado `P057`) y 15 patrones sin ligadura caen de jefes de mazmorra/banda al 30 % o 35 % con una copia máxima por muerte (incluidos `P075` Shazzrah, `P076` Vaelastrasz y `P077` Ouro). Las 15 piezas épicas de habilidad 300 son BoE, cubren P1–P6 con la escalera 66/68/72/74/78/80 y no exigen Peletería para equiparse.
- **Refuerzos de pierna (`P067`–`P074`):** consumibles comerciables que aplican un encantamiento permanente en el espacio nativo de piernas (`SPELL_EFFECT_ENCHANT_ITEM`), consumen una unidad, exigen nivel de usuario y un umbral nativo de nivel de prenda (`BaseLevel` frente a `RequiredLevel`, limitado a 60 para `P073`/`P074`), sustituyen el encantamiento permanente existente (incluidos hilos de sastrería), ligan la prenda encantada y no se duplican en la misma pieza.
- **80 objetos existentes ajustados** (estadísticas fijas; 5 piezas de malla pasan además a nivel 40) y **37 recetas existentes ajustadas** en sus materiales (42 filas de ahorro). Los ajustes conservan nombre, nivel de objeto, calidad, modelo, vinculación, armadura, resistencias, conjuntos y efectos existentes.
- **Sin material nuevo, módulo ni parche de core:** los materiales de banda son objetos base existentes y los refuerzos usan el mecanismo nativo de encantamiento permanente. El contrato técnico, las desviaciones y la matriz de validación están en [`features/classic-leatherworking-1-300.md`](features/classic-leatherworking-1-300.md).

#### 🧵 Sastrería clásica 1–300

- **69 recetas nuevas** de Sastrería para habilidad 1–300 y nivel de uso 5–60: **52 prendas de tela** (30 inusuales, 7 raras y 15 épicas), **8 bolsas de profesión** (minería, gemas, ingeniería e inscripción; 12–18 huecos) y **9 hilos de piernas** permanentes. Las 15 prendas épicas (`S038`–`S042` y `S060`–`S069`) son **BoE** (vinculación al equipar) y no exigen Sastrería para equiparse; la escalera épica queda alineada con Peletería/Herrería por nivel de objeto y fase: 66 (P1), 68 (P4 ZG), 72 (P5 AQ20), 74 (P3 BWL), 78 (P5 AQ40) y 80 (P6 Naxxramas), con armadura y estadísticas reescaladas en `S039` (72→74), `S040` (76→72) y `S042` (83→80).
- **41 recetas se aprenden en instructores** de `mod-individual-progression`: **`636` (Journeyman, hasta 75), `637` (Expert, hasta 150) y `638` (Artisan, todas)**; Lawrence Schneider (`1300`) usa `636` y la rama Sombras `108` queda intacta. **28 recetas** usan patrones (`Patrón: …`): 22 patrones de vendedor (18 de nivel 300 BoP a 5 oros por reputación —incluidos `S062`/`S064`/`S067` Exaltado— y 4 comerciables sin reputación de los proveedores de Bahía del Botín, Gadgetzan, Vista Eterna y Cuna del Invierno) y 6 patrones de botín sin ligadura (`S061` Gehennas, `S063` Nefarian, `S065` Hakkar, `S066` Moam, `S068` C'Thun y `S069` Sapphiron, 35 %, una copia máxima, sin `conditions`). Todos los patrones son visibles (`Flags=64`). Si se reejecuta `professions.sql` del módulo, hay que reaplicar la SQL de Sastrería.
- **Bolsas (`S043`–`S050`):** objetos comerciables ligados al equipar, sin nivel de uso, filtrados por familia de profesión (`BagFamily` de minería, gemas, ingeniería e inscripción) y con la capacidad indicada por el libro.
- **Hilos de piernas (`S051`–`S059`):** consumibles comerciables que aplican un encantamiento permanente en el espacio nativo de piernas (`SPELL_EFFECT_ENCHANT_ITEM`), consumen una unidad, exigen nivel de usuario y un umbral nativo de nivel de prenda (`BaseLevel` frente a `RequiredLevel`, hasta 60), sustituyen el encantamiento permanente existente (incluidos los refuerzos de Peletería), ligan la prenda encantada y no se acumulan en la misma pieza. Incluyen efectos múltiples (`+3 ESP y +2 INT`, `+12 PH y +4 AGU`, `+9 PH y +3 MP5`).
- **71 objetos/recetas existentes ajustados:** 67 objetos solo actualizan estadísticas fijas (38 solo atributos y 29 atributos y coste) y 33 recetas solo actualizan materiales (29 de ellos también cambian atributos y 4 bolsas solo coste). Se conservan nombre, nivel de objeto, calidad, modelo, vinculación, requisitos, armadura, resistencias, conjuntos y efectos existentes (incluido el efecto `9398` de `14103`).
- **Sin material nuevo, módulo ni parche de core:** los materiales son objetos base existentes; los hilos usan el mecanismo nativo de encantamiento permanente. El contrato técnico, las desviaciones (umbral de nivel de prenda nativo y topes de habilidad a 300) y la matriz de validación están en [`features/classic-tailoring-1-300.md`](features/classic-tailoring-1-300.md).

#### ⚗️ Alquimia clásica 1–300

- **57 recetas nuevas** de Alquimia para habilidad 1–300 y nivel de uso 5–60: **18 pociones**, **34 elixires** (batalla y guardián) y **5 frascos**. Incluyen restauración instantánea de salud/maná, mejoras temporales de 15–30 s, bálsamos de una hora y la **Poción de concentración** (`A030`), que canaliza 10 s sentado y fuera de combate para recuperar 260 maná cada 2 s (5 pulsos).
- **39 recetas de instructor** (`A001`–`A039`) en las plantillas de `mod-individual-progression`: **`611` (Journeyman, hasta 75), `612` (Expert, hasta 150) y `613` (Artisan, todas)**, con 60 filas `trainer_spell`. Si se reejecuta `professions.sql` del módulo, hay que reaplicar la SQL de Alquimia.
- **18 fórmulas** (`Receta: …` en español) visibles para cualquier jugador (`A040`–`A057`), clase `9`, subclase `6`, Alquimia `171` a 300 y `Flags=64` sin ocultación; **7 son BoP y se venden por reputación:** Alba Argenta `11536` (`A040` Honorable 5 oros, `A041` Venerado 8 oros), Hermandad del Torio `12944` (`A042` Honorable 5 oros, `A043` Amistoso 3 oros), Círculo Cenarion `15179` (`A044` Honorable 5 oros, `A045` Venerado 8 oros) y Tribu Zandalar `14921` (`A052` Honorable 6 oros). **11 son botines sin ligadura** con una tirada compartida, máximo una copia por muerte, sin `conditions` y dentro de la banda 30–50 %: `A046` Gandling 30 %, `A047` Drakkisath 30 %, `A048` Hydrospawn 30 %, `A049` Golemagg 40 %, `A050` Magmadar 40 %, `A051` Vaelastrasz 50 %, `A053` Thekal 30 %, `A054` Kurinnaxx 40 %, `A055` Ossirian 50 %, `A056` Chromaggus 45 % y `A057` Dagran Thaurissan 30 %.
- **Reglas de consumibles nativas:** los elixires de batalla y guardián duran 1 h, se pierden al morir y son exclusivos por categoría mediante `spell_group` (`1` batalla, `2` guardián); ambos pueden coexistir. Los frascos duran 1 h, persisten tras morir y ocupan ambos grupos, por lo que sustituyen/bloquean los elixires. Las pociones comparten la categoría nativa `4` con 60 s de reutilización y el bloqueo de poción en combate de 3.3.5a; usan efectos nativos de curación, energía, auras y valoraciones (índice de golpe/crítico/celeridad, pericia, defensa, esquiva). Las filas nuevas de `item_template` replican la categoría/cooldown nativos de consumible (`4`/60000 en pociones; `79`/3000 en elixires y frascos).
- **33 recetas clásicas ajustadas** (`R001`–`R033`): las 33 actualizan materiales y dosis; **18 objetos** reciben clones privados de su hechizo de uso `90914`–`90931` con el nuevo valor de efecto y se repuntan mediante `item_template.spellid_1` (los hechizos base compartidos no se modifican; los clones de elixir guardián conservan su pertenencia al grupo `2`); **33** filas `skilllineability_dbc` fijan la habilidad mínima propuesta; **15** recetas de instructor reciben `ReqSkillRank` en `trainer_spell` (26 filas de las plantillas `611`/`612`/`613`); la receta `3830` de `R012` alinea `RequiredSkillRank=140`. Se conservan nivel de uso, duración, umbrales de color existentes y fuente de aprendizaje.
- **Sin material nuevo, NPC nuevo, módulo ni parche de core:** se reutilizan iconos/modelos de consumibles existentes y el icono de receta `15274`; los frascos usan `Vial imbuido` (`18256`) como pide el libro. El contrato técnico, las desviaciones (topes de habilidad a 300, probabilidades interpretadas como porcentaje y precios de venta escogidos) y la matriz de validación están en [`features/classic-alchemy-1-300.md`](features/classic-alchemy-1-300.md).

#### ⚙️ Ingeniería clásica 1–300

- **56 recetas nuevas** de Ingeniería (`I001`–`I056`) para habilidad 1–300 y nivel 1–60: armas de fuego/arcos/ballestas, munición, bombas, filtros, gafas, armaduras de placas, abalorios, miras, herramientas, señales y un autómata de reparación. **38 son de instructor** (`I001`–`I038`): 32 comunes en las plantillas de `mod-individual-progression` **`626` (Journeyman, hasta 75), `627` (Expert, hasta 150) y `628` (Artisan, todas)** (60 filas `trainer_spell`) y 6 de especialización en las plantillas base **`103` Goblin** (`I021`, `I027`, `I036`; `ReqAbility1=20222`) y **`109` Gnomo** (`I022`, `I026`, `I035`; `ReqAbility1=20219`). Reaplicar la SQL de Ingeniería tras actualizar `professions.sql` o `vanilla_item_changes.sql` del módulo.
- **18 esquemas** (`Esquema: …`, `I039`–`I056`): objetos visibles para cualquier jugador (`Flags=64`), clase `9`, subclase `3`, nivel 60, Ingeniería `202` a `300` y sin aprendizaje automático. **8 esquemas BoP se venden por reputación:** Lokhtos Darkbargainer (`12944`, Hermandad del Torio Honorable, 5 oros) vende `I039`/`I040`; Miranda Breechlock (`11536`, Alba Argenta Amistoso 3 oros / Reverenciado 9 oros) vende `I041`/`I042`; Mishta (`15179`, Círculo Cenarion Amistoso 3 oros / Reverenciado 9 oros) vende `I043`/`I044`; Rin'wosho el Comerciante (`14921`, Tribu Zandalar Honorable, 6 oros) vende `I049`/`I050`. **10 esquemas sin ligadura caen de jefes** con tirada compartida, máximo una copia, sin `conditions` y dentro de la banda 30–50 %: `I045` Argelmach 30 %, `I046` Gandling 30 %, `I047` Drakkisath 30 %, `I048` Willey 30 %, `I051` Golemagg 45 %, `I052` Garr 40 %, `I053` Chromaggus 50 %, `I054` Broodlord 45 %, `I055` Ossirian 50 % e `I056` Kurinnaxx 40 %. Los esquemas de rama `I052`/`I053` conservan `requiredspell` `20222`/`20219` para impedir que la otra rama los aprenda.
- **Ramas y mecánicas nativas:** los abalorios y esquemas de rama usan `requiredspell` para exigir la especialización; las bombas de rama pueden usarlas ambos especialistas. Las bombas comparten la categoría nativa `24`/60 s y llevan `SPELL_ATTR2_CANT_CRIT` (sin críticos ni escalado); los filtros usan la categoría de poción de protección `4`/60 s (el libro indica 120 s, normalizado a la recarga nativa de 60 s); los abalorios tienen 120 s propios y categoría compartida `1141`/20 s, salvo `I036` Recoil Mortar que conserva 120 s propios pero usa la categoría de bomba `24`/60 s; las señales reutilizan los visuales de bengala (verde/Blanco) con categoría `1168`/2 min; la Línea de evacuación (`I020`) usa caída lenta 8 s y categoría `1199`/5 min compartida con la Capa paracaídas existente (`10518`); el Autómata de mantenimiento (`I048`) invoca la plantilla nueva `90400` solo-reparación durante 3 min con categoría `1193`/15 min compartida con el Robot de reparación de campo 74A (`18232`); las miras (`I037`, `I054`) aplican encantamientos permanentes de arma a distancia `4200`/`4201` (+5/+9 índice de golpe crítico a distancia).
- **Ajustes:** **29 recetas clásicas** (`R001`–`R029`) actualizan solo materiales y dosis fijas (`EffectBasePoints_1`/`EffectDieSides_1`); **2 objetos existentes** (`10518`, `18232`) alinean sus categorías de reutilización. Se conservan requisitos, efectos base y nombres.
- **Sin material nuevo, módulo ni parche de core:** el único NPC nuevo es la plantilla de invocación `90400`; las miras usan `SpellItemEnchantment` `4200`–`4201` y efecto nativo `53`. El contrato técnico, las desviaciones (mina retardada, daño extra a mecánicos, ignorar armadura, duración PvP de ralentización, filtros a 60 s nativos frente a 120 s del libro, límite de grupo de señales, acceso de grupo al autómata y bloqueo de 30 s tras equipar abalorios) y la matriz de validación están en [`features/classic-engineering-1-300.md`](features/classic-engineering-1-300.md).

#### ✨ Encantamiento clásico 1–300

- **48 encantamientos nuevos** (`N01`–`N48`) para habilidad 1–300 y nivel de objeto 5–60, con nombres y efectos del libro y nombres/descripciones en inglés redactados de forma coherente. Todos usan efecto permanente nativo `53`, una fila propia de `SpellItemEnchantment` (`4300`–`4347`) y un pergamino comerciable nuevo (`92900`–`92947`) enlazado por `EffectItemType_1`; el pergamino se crea sobre vitela y no exige Encantamiento a quien lo usa.
- **30 recetas de instructor** (`N01`–`N30`) en las plantillas de `mod-individual-progression`: **`621` (<=75: 6 recetas), `622` (<=150: 13 recetas) y `623` (todas las nuevas hasta 290)** con 49 filas `trainer_spell`. Precios por tramo del libro: 1 plata (<=75), 5 platas (<=150), 20 platas (<=225) y 75 platas (226–300). Reaplicar la SQL de Encantamiento tras actualizar `professions.sql` del módulo.
- **18 fórmulas nuevas de nivel 60** (`Fórmula: …`, `N31`–`N48`): **6 de vendedor** BoP (`bonding=1`) con reputación y precio en objeto y `npc_vendor` (`N31` Miranda `11536` Alba Argenta Honorable 5 oros; `N32`/`N36` Kania `15419` Círculo Cenarion Reverenciado 8/10 oros; `N33` Lokhtos `12944` Hermandad del Torio Honorable 6 oros; `N34` Meilosh `11557` Fauces de Madera Reverenciado 8 oros; `N35` Rin'wosho `14921` Tribu Zandalar Honorable 8 oros), y **12 de botín** sin ligadura (`bonding=0`) con tirada compartida, una copia máxima y 30 % en la banda 30–50 % (`N37` Hydrospawn 30 %, `N38` Balnazzar 30 %, `N39` Drakkisath 30 %, `N40` Tortheldrin 30 %, `N41` Malicia 30 %, `N42` Gandling 30 %, `N43` Lucifron 30 %, `N44` Ragnaros 30 %, `N45` Nefarian 30 %, `N46` Vaelastrasz 30 %, `N47` Hakkar 30 %, `N48` Skeram 30 %). **Todas usan `Flags=64`, son visibles para cualquier jugador y los botines no llevan `conditions`.**
- **Recuperación de 11 fórmulas clásicas de habilidad 300** (`C25086`, `C25081`, `C25082`, `C25083`, `C25084`, `C25078`, `C25074`, `C25079`, `C25073`, `C25080`, `C25072`): 11 fórmulas nuevas `92966`–`92976` que enseñan los hechizos base existentes sin tocar sus fórmulas y rutas originales. **6 vendedores** (Reverenciado, 10 oros: `C25081`/`C25072` Lokhtos; `C25082` Kania; `C25083` Meilosh; `C25079` Miranda; `C25080` Rin'wosho) y **5 botines sin ligadura** (`C25086` Drakkisath 30 %, `C25084` Malicia 30 %, `C25078` Lucifron 30 %, `C25074` Hydrospawn 30 %, `C25073` Gandling 30 %), también sin condiciones, visibles para cualquier jugador y dentro de la banda 30–50 %.
- **Nivel de objeto, ranuras y varas:** `BaseLevel` exige el nivel de `RequiredLevel` de la pieza (con respaldo `ItemLevel` si es 0); las recetas de nivel 60 (nuevas, 11 recuperadas y `20035`/`20036`/`22750`) usan `BaseLevel=55` como aproximación nativa a la regla “nivel 55+ con nivel 60”, dejando documentadas las cláusulas `ilvl>=60`/portador 60 no expresables sin script. Máscaras por ranura: armaduras `31` con tipo de inventario, escudos `64`, armas cuerpo a cuerpo `189939` y 2M `1378`; `EffectMiscValueB_1` usa `14` armadura/`15` arma. Las recetas nuevas exigen la vara por tramos de habilidad del libro (cobre `6` hasta 99, plata `7` 100–149, oro `8` 150–199, veraplata `9` 200–289 y arcanita `10` 290–300). “Solo mano principal” y evitar dobles bonos de Furia 2M quedan como limitaciones nativas.
- **Poder de hechizo por escuela:** Fuego/Escarcha/Sombras reutilizan las auras de equipo base `25065`/`25066`/`25064`; Arcano/Naturaleza/Sagrado usan 3 hechizos ocultos nuevos `91148`–`91150` (+20 solo daño de escuela, sin curar). El poder de sanación/genérico usa la estadística nativa `45`.
- **40 recetas clásicas ajustadas:** las 40 reciben arrays finales de materiales, `BaseLevel` y `MinSkillLineRank` del libro conservando sus curvas de color; **14 cambios de efecto** usan clones privados de `SpellItemEnchantment` (`4348`–`4361`) sin mutar las filas base compartidas; **15** recetas actualizan descripciones en inglés/español (los 14 cambios más `C25086`, que sustituye su antigua restricción de nivel 35 por nivel 55). No se modifica ningún objeto base ni `trainer_spell` existente en el rebalanceo.
- **Sin material nuevo, NPC nuevo, módulo ni parche de core:** los 77 objetos nuevos son 48 pergaminos y 29 fórmulas; las únicas filas de hechizo adicionales son las 3 auras ocultas. El contrato técnico, la aproximación de nivel 60, las limitaciones nativas y la matriz de validación están en [`features/classic-enchanting-1-300.md`](features/classic-enchanting-1-300.md).

#### 🎓 Recetas de maestría de nivelación (30/45)

Las siete profesiones clásicas tienen **recetas de maestría de nivelación** (`26` en total: 6 de Herrería, 4 de Peletería, 4 de Sastrería y 2 por cada una de las otras cuatro profesiones) con objetos fabricados **calidad 4 y BoP**, sin `RequiredSkill` para equiparlos y sin materiales de fabricación nuevos. Se aprenden únicamente con **patrones/planos/fórmulas BoP** (`Flags=64`) obtenidos mediante cadenas de misiones propias; los objetos de misión son **BoP de clase 12**, `maxcount=1`, `SellPrice=0` y caen al **100 %** de un jefe concreto (no son comprables en subasta). Cada cadena tiene un breadcrumb en instructores de capital y dos pruebas en un maestro neutral fuera del camino.

| Profesión | Tramo 1 (nivel 30 / skill 150 / ilvl 40) | Tramo 2 (nivel 45 / skill 225 / ilvl 58) | Maestro neutral |
|---|---|---|---|
| Herrería | Cota de Guerra Templada (`93142`, malla DPS), Baluarte Carmesí (`93144`, escudo) y Yelmo de la Luz Templada (`93146`, malla con intelecto) | Quijotes Forjados en Yunque (`93148`, placa DPS), Coraza de la Forja Primigenia (`93150`, placa tanque) y Espaldares del Yunque Vivo (`93152`, placa con intelecto) | Brak Forjafuego — Tierras Inhóspitas (`90500`) |
| Peletería | Capa del Rastreador Experto (`93106`) + Manto de Pluma Estelar del Experto (`93154`, caster) + Manto del Guardián del Bosque Experto (`93156`, sanador) | Jubón del Maestro Peletero (`93107`, absorbe 120 daño al 15 %) + Leotardos de Pluma Estelar del Maestro (`93158`) + Leotardos del Guardián del Bosque del Maestro (`93160`) | Tessah Colmillorroto — Tierras Altas de Arathi (`90501`) |
| Sastrería | Manto del Tejedor Experto (`93112`), Sombrero del Tejedor de Hechizos Experto (`93162`, caster DPS) y Corona del Tejedor de Luz Experto (`93164`, sanador) | Túnica del Maestro Tejedor (`93113`, modelo Mystical Robe), Leotardos del Tejedor de Hechizos del Maestro (`93166`) y Leotardos del Tejedor de Luz del Maestro (`93168`) | Maestro Tejedor Orlan — Colinas de Trabalomas (`90502`) |
| Alquimia | Elixir de Maestría (`93118`), guardián 1 h | Frasco de Maestría (`93119`), +12 a todos los atributos, 1 h, persiste muerte, ambos grupos | Boticario Vex — Pantano de las Penas (`90503`) |
| Ingeniería | Gafas de Precisión (`93124`) | Núcleo de Artilugio (`93125`), trinquete único con absorción de 600 daño (3 min) | Nix Chispachatarra — Desolación (`90504`) |
| Joyería | Anillo del Artesano Experto (`93130`), único | Sello del Joyero Maestro (`93131`), trinquete único que restaura 450 vida y 300 maná (3 min) | Eldra Tallagema — Las Mil Agujas (`90505`) |
| Encantamiento | Aceite de Arma del Maestro (`93136`), mejora temporal de 1 h (+10 PH, +15 AP, +6 Agu) | Pergamino de Arma Consagrada (`93137`), mejora permanente (+12 PH, +18 AP, +8 Agu) que liga el arma | Encantadora Selune — Montañas de Alterac (`90506`) |

- **Cadena de misiones (`91100`–`91120`):** 7 breadcrumbs (uno por profesión en los instructores de capital) y 14 pruebas de maestro. Las pruebas piden el objeto de misión del jefe correspondiente (Herod, Tuten'kash, Doan, Glutton, Thermaplugg, Electrocutioner 6000, Amnennar, Archaedas, Razorlash, Zum'rah, Noxxion, Grimlok, Ukorz Sandscalp y Celebras) y entregan **todos** los patrones BoP de su tramo como recompensas fijas (`RewardItem1..3`, cantidad 1, sin `RewardChoiceItemID`).
- **Diseño:** los efectos usan datos nativos (equipo, uso, procs y encantamientos `53`/`54`), sin parche de core ni módulo. Los patrones y objetos de misión no se venden ni se subastan; los objetos de misión caen siempre del jefe indicado y los patrones quedan ligados al recogerlos.

### <a id="transfiguracion"></a>✨ Transfiguración

- La **Marca de Transfiguración** (`90001`) es la moneda propia del sistema de apariencias. Se obtiene al 100 % de jefes seleccionados de mazmorras de nivel alto y bandas clásicas:
  - 1 marca por los jefes finales de BRD, LBRS, UBRS, Scholomance, Stratholme vivo/no muerto y las tres alas de La Masacre, y por los jefes normales de MC/BWL;
  - 2 marcas por Onyxia, Hakkar y Ossirian;
  - 3 marcas por Ragnaros, Nefarian, C'Thun y Kel'Thuzad.
- El SQL reparte la moneda, pero **no configura el gasto**: el módulo Transmog decide cómo se consume la Marca.
- **Salvedades de fuentes:** en MC, la marca de Mayordomo está asignada a la criatura `12018`, no al cofre `179703`; el SQL no garantiza por sí solo el total de 12 marcas del comentario y conviene comprobar que `12018` tenga un `lootid` válido. El objetivo de Kel'Thuzad `15990` no cubre por sí solo la entrada Naxxramas de Individual Progression (`351019`); esa integración sigue pendiente de revisión.

### <a id="monturas-progresion"></a>🐎 Monturas y progresión

- **Monturas terrestres:** Aprendiz jinete (`33388`) se aprende a nivel **30** y Oficial jinete (`33391`) a nivel **60**. Los objetos de montura lenta/rápida se ajustan a 30/60 con excepciones explícitas para monturas rápidas especiales. No cambian precios, reputación, calidad ni requisitos de vuelo (225/300).
- **Cuatro monturas raciales desbloqueadas:** se eliminan condiciones de progresión de Individual Progression para el Lobo Negro (`46099`, vendedor `3362`), el Kodo Blanco (`46100`, vendedor `3685`), el Caballo Esquelético Negro (`46308`) y el Caballo de Guerra Esquelético Ocre (`47101`, vendedor `4731`). El SQL no añade nuevas entradas de venta.
- Estos cambios se aplican **después** de los datos de monturas de Individual Progression; una actualización del módulo puede restaurar los requisitos originales.

### <a id="botin-economia"></a>💰 Botín, economía y objetos

- **Recetas de profesión de botín de jefe:** todas las recetas de botín de las siete profesiones usan tiradas independientes con probabilidad dentro de la banda obligatoria **30–50 %** (valores actuales entre 30 % y 50 %; el validador de profesiones rechaza cualquier probabilidad fuera de ese rango).
- **Referencias BoE del mundo ×5:** se multiplican por 5 (con tope 100 %) las probabilidades de 2.512 filas de referencia anidadas en 315 tablas de botín (`reference_loot_template`). No significa multiplicar por 5 todo el botín ni crear objetos nuevos; la base de cálculo está fijada en el SQL para que reaplicarlo no acumule ×5.
- **Pata de reptador monstruoso** (`6184`): probabilidad fijada al 70 % en la tabla de botín `1088`; el SQL no crea la fila si falta.
- **Hacha, martillo y espada de Torbellino** (`6975`, `6976`, `6977`): añaden +11 de agilidad como tercera estadística.
- **Talismán etéreo** (`4430`): pasa a calidad rara, nivel de objeto 48 y ajusta sus valores de estadística a 8 y 5 sin cambiar los tipos de estadística.

### <a id="servicios-modulos"></a>🛠️ Servicios, módulos y cliente

Estos servicios proceden de módulos instalados; el catálogo los incluye porque el jugador los percibe, aunque su código y gran parte de sus IDs no pertenezcan al proyecto.

| Servicio / módulo | Qué encuentra el jugador |
|---|---|
| **Reagent Bank Account** + personalización propia | **Rizzik Copperstash / Rizzik Guardacobre**, banquero de componentes, con modelo goblin, nombre/título localizados y presencia en las 8 capitales de facción: Orgrimmar, Entrañas, Cima del Trueno, Lunargenta, Ventormenta, Forjaz, Darnassus y El Exodar. |
| **Transmog** | Sistema de apariencias; el proyecto aporta la Marca de Transfiguración y su reparto. |
| **MorphSummon** (`mod-morphsummon`) | Desbloqueo de apariencias para esbirros de brujo, caballeros de la Muerte y magos, además de armas de guardia vil. El catálogo de 79 esencias (`91001`–`91079`) y sus fuentes está en [`reference/morphsummon-essence-sources.md`](reference/morphsummon-essence-sources.md). |
| **Individual Progression** | Progresión por expansiones, Naxxramas clásico y reglas de monturas; el proyecto añade overlays de monturas y botín de curiosidades sobre sus datos. |
| **Character Services** | Servicios de personaje y NPC de niveles asociados. |
| **Playerbots / MultiBot Bridge** | Bots de grupo/chat y puente de addon; no debe confundirse con personajes normales de la casa de subastas. |
| **Dungeon Clear** | Automatización de mazmorras con bots. |
| **Quest Loot Party** | Reparto de botín de misión en grupo. |
| **AH Bot Plus** | Actividad configurable de la casa de subastas. |

**Cliente y addons:** el cliente necesita el parche raíz (`patch-Z.mpq` regular o HD) y el parche de idioma (`patch-enUS-Z.mpq` o `patch-esES-Z.mpq`). Los parches incluyen los DBC no localizados, `Spell.dbc` bilingüe en los parches de idioma, el modelo/recurso del Jinete Oscuro y ajustes de interfaz del cliente HD. Los addons Questie y AtlasLoot tienen copias versionadas; DungeonClear, MultiBot-Chatless y PlayerbotManager se enlazan como complementarios, pero sus revisiones no están fijadas en este repositorio. Consulta [`components/client-assets.md`](components/client-assets.md) y el [`README.md`](../../README.md) de instalación.

<a id="referencia-tecnica"></a>
## Referencia técnica para agentes

<a id="reglas-ids"></a>
### Reglas de lectura

- **Un namespace es una tabla, DBC o dominio de base de datos independiente.** El mismo número en dominios distintos no colisiona por sí solo; los solapamientos intencionados están listados más abajo.
- **Este registro no es una reserva global.** Recoge identificadores evidenciados por el repositorio o por integraciones necesarias. Un ID ausente de una consulta o de esta tabla no es un ID libre.
- `Presente en DBC versionado` significa que la fila se comprobó en el fichero de `dbc/` de este repositorio el 2026-12-22. No demuestra que la copia instalada en `env/dist/bin/dbc` ni el MPQ del cliente estén sincronizados.
- La revisión de esta tabla se apoya en el SQL versionado, `manifest.txt`, los documentos de características y los DBC versionados. No se consultó DEV ni se validó comportamiento en partida.

<a id="ids-propios"></a>
### Identificadores propios

| Dominio / tabla o DBC | IDs o rangos | Uso / propietario | Fuente | Contrato y evidencia |
|---|---|---|---|---|
| `item_template` / `Item.dbc` | `90001` | Marca de Transfiguración | `transmog_currency_loot.sql` | Presente en `dbc/Item.dbc`; despliegue y consumo por Transmog no verificados en esta revisión. |
| `item_template` / `Item.dbc` | `90002`–`90005` | Curiosidades de bandas (MC, BWL, AQ40, Naxx40) | `raid_gear_vendor.sql` | Presentes en `dbc/Item.dbc`; despliegue no verificado. |
| `item_template` / `Item.dbc` | `90010`–`90035` | Curiosidades de las 26 rutas de mazmorra | `dungeon_gear_vendor.sql` | Presentes en `dbc/Item.dbc`; despliegue no verificado. |
| `item_template` / `item_dbc` / `Item.dbc` | `90050` | Glifo de Desgarro mágico (glifo menor de guerrero) | `glyph_of_magical_rend.sql` | Presente en `dbc/Item.dbc`; el SQL también crea el overlay `item_dbc`; contrato de parches descrito en `client-assets.md`. |
| `item_template` / `Item.dbc` | `91001`–`91079` | 79 esencias de desbloqueo de MorphSummon | DBC y fork del módulo; el SQL fuente no está en este repositorio | Presentes en `dbc/Item.dbc`; el catálogo de fuentes está en `reference/morphsummon-essence-sources.md`. Validación de comportamiento pendiente (DEBT-006). |
| `item_template` / `Item.dbc` | `92060`–`92064` | Componentes y Vigilia de Lordaeron de las misiones de paladín Renegado | `forsaken_paladin_quests.sql` | Plantillas de servidor definidas. **Ausentes** de `dbc/Item.dbc` y de ambos parches raíz por ADR-0007 decisión 3 (aplazada). |
| `item_template` / `item_dbc` / `Item.dbc` | `92200`–`92351` | 152 objetos nuevos de Herrería clásica 1–300: 112 originales, 20 objetos endgame (`92312`–`92329`, `92350`–`92351`) y 20 planos `Planos: …` (`92330`–`92349`) | `classic_blacksmithing_recipes.sql` y DBC | Presentes en `dbc/Item.dbc` y en ambos parches raíz; el SQL también crea `item_dbc` y `item_template_locale` esES. Despliegue no verificado. |
| `spell_dbc` / `Spell.dbc` | `90200`–`90311`, `90325`–`90344` | 112 recetas originales de Herrería y 20 recetas endgame de habilidad 300 | `classic_blacksmithing_recipes.sql` y DBC | Presentes en `dbc/Spell.dbc` y en ambos parches de idioma; nombres en `enUS` y `esES`. Despliegue no verificado. |
| `spell_dbc` / `Spell.dbc` | `90312`–`90321`, `90322`–`90324` | 10 hechizos de uso temporal, 2 auras de daño al bloquear y 1 aura de velocidad | `classic_blacksmithing_recipes.sql` y DBC | Presentes en `dbc/Spell.dbc` y en ambos parches de idioma; las mejoras usan el espacio temporal nativo de 60 min. Despliegue no verificado. |
| `skilllineability_dbc` / `SkillLineAbility.dbc` | `30200`–`30331` | 132 filas de recetas de Herrería (línea `164`) | `classic_blacksmithing_recipes.sql` y DBC | Presentes en `dbc/SkillLineAbility.dbc` y en ambos parches raíz. Despliegue no verificado. |
| `spellitemenchantment_dbc` / `SpellItemEnchantment.dbc` | `3900`–`3909` | 10 definiciones de mejoras temporales de Herrería | `classic_blacksmithing_recipes.sql` y DBC | Presentes en `dbc/SpellItemEnchantment.dbc` y en ambos parches raíz; overlay de servidor en el SQL. Despliegue no verificado. |
| `item_template` / `item_dbc` / `Item.dbc` | `92400`–`92473`, `92474`–`92494` | 74 objetos nuevos de Joyería y 21 diseños (`Boceto: …`) | `classic_jewelry_recipes.sql` y DBC | Presentes en `dbc/Item.dbc` y en ambos parches raíz; el SQL también crea `item_dbc` y `item_template_locale` esES. Despliegue no verificado. |
| `spell_dbc` / `Spell.dbc` | `90400`–`90473` | 74 recetas nuevas de Joyería | `classic_jewelry_recipes.sql` y DBC | Presentes en `dbc/Spell.dbc` y en ambos parches de idioma; nombres en `enUS` y `esES`. Despliegue no verificado. |
| `skilllineability_dbc` / `SkillLineAbility.dbc` | `30400`–`30473` | 74 filas de recetas de Joyería (línea `755`) | `classic_jewelry_recipes.sql` y DBC | Presentes en `dbc/SkillLineAbility.dbc` y en ambos parches raíz. Despliegue no verificado. |
| `itemlimitcategory_dbc` / `ItemLimitCategory.dbc` | `100` | Categoría `Burning Forge Rings` / `Anillos de la Forja Ardiente` (cantidad 1) para los seis anillos épicos | `classic_jewelry_recipes.sql` y DBC | Presente en `dbc/ItemLimitCategory.dbc`, overlay de servidor y ambos parches raíz. Despliegue no verificado. |
| `item_template` / `item_dbc` / `Item.dbc` | `92500`–`92573`, `92574`–`92595`, `93000`–`93005` | 77 objetos nuevos de Peletería (`92500`–`92573` y `93003`–`93005`) y 25 patrones (`Patrón: …`, `92574`–`92595` y `93000`–`93002`) | `classic_leatherworking_recipes.sql` y DBC | Presentes en `dbc/Item.dbc` y en ambos parches raíz; el SQL también crea `item_dbc` y `item_template_locale` esES. Despliegue no verificado. |
| `spell_dbc` / `Spell.dbc` | `90500`–`90573`, `90574`–`90581`, `90582`–`90584` | 77 recetas nuevas de Peletería (`90582`–`90584` para `P075`–`P077`) y 8 hechizos de uso de refuerzos permanentes | `classic_leatherworking_recipes.sql` y DBC | Presentes en `dbc/Spell.dbc` y en ambos parches de idioma; nombres/descripciones en `enUS` y `esES`. Despliegue no verificado. |
| `skilllineability_dbc` / `SkillLineAbility.dbc` | `30500`–`30576` | 77 filas de recetas de Peletería (línea `165`; `P075`–`P077` usan `30574`–`30576`) | `classic_leatherworking_recipes.sql` y DBC | Presentes en `dbc/SkillLineAbility.dbc` y en ambos parches raíz. Despliegue no verificado. |
| `spellitemenchantment_dbc` / `SpellItemEnchantment.dbc` | `4000`–`4007` | 8 definiciones de refuerzos permanentes de pierna de Peletería | `classic_leatherworking_recipes.sql` y DBC | Presentes en `dbc/SpellItemEnchantment.dbc` y en ambos parches raíz; overlay de servidor en el SQL. Despliegue no verificado. |
| `item_template` / `item_dbc` / `Item.dbc` | `92600`–`92696` | 69 objetos nuevos de Sastrería (prendas, bolsas e hilos; `S060`–`S069` epics en `92678`, `92688`–`92696`) y 28 patrones (`Patrón: …`, `92659`–`92677`, `92679`–`92687`) | `classic_tailoring_recipes.sql` y DBC | Presentes en `dbc/Item.dbc` y en ambos parches raíz; el SQL también crea `item_dbc` y `item_template_locale` esES. Despliegue no verificado. |
| `spell_dbc` / `Spell.dbc` | `90600`–`90658`, `90668`, `90669`–`90677`, `90659`–`90667` | 69 recetas nuevas de Sastrería (`S060`–`S069` usan `90668`–`90677`) y 9 hechizos de uso de hilos de piernas | `classic_tailoring_recipes.sql` y DBC | Presentes en `dbc/Spell.dbc` y en ambos parches de idioma; nombres/descripciones en `enUS` y `esES`. Despliegue no verificado. |
| `skilllineability_dbc` / `SkillLineAbility.dbc` | `30600`–`30668` | 69 filas de recetas de Sastrería (línea `197`; `S060`–`S069` usan `30659`–`30668`) | `classic_tailoring_recipes.sql` y DBC | Presentes en `dbc/SkillLineAbility.dbc` y en ambos parches raíz. Despliegue no verificado. |
| `spellitemenchantment_dbc` / `SpellItemEnchantment.dbc` | `4100`–`4108` | 9 definiciones de hilos de piernas permanentes de Sastrería (incluidos efectos múltiples) | `classic_tailoring_recipes.sql` y DBC | Presentes en `dbc/SpellItemEnchantment.dbc` y en ambos parches raíz; overlay de servidor en el SQL. Despliegue no verificado. |
| `item_template` / `item_dbc` / `Item.dbc` | `92700`–`92756`, `92757`–`92774` | 57 consumibles nuevos de Alquimia (`A001`–`A057`) y 18 fórmulas (`Receta: …`) | `classic_alchemy_recipes.sql` y DBC | Presentes en `dbc/Item.dbc` y en ambos parches raíz; el SQL también crea `item_dbc` y `item_template_locale` esES. Despliegue no verificado. |
| `spell_dbc` / `Spell.dbc` | `90800`–`90856`, `90857`–`90913`, `90914`–`90931` | 57 recetas nuevas de Alquimia, 57 hechizos de uso de consumibles y 18 clones privados de uso para objetos existentes ajustados | `classic_alchemy_recipes.sql` y DBC | Presentes en `dbc/Spell.dbc` y en ambos parches de idioma; nombres/descripciones en `enUS` y `esES`; hechizos base compartidos intactos. Despliegue no verificado. |
| `skilllineability_dbc` / `SkillLineAbility.dbc` | `30700`–`30756` | 57 filas de recetas de Alquimia (línea `171`) | `classic_alchemy_recipes.sql` y DBC | Presentes en `dbc/SkillLineAbility.dbc` y en ambos parches raíz. Despliegue no verificado. |
| `item_template` / `item_dbc` / `Item.dbc` | `92800`–`92855`, `92856`–`92873` | 56 objetos fabricados de Ingeniería (`I001`–`I056`) y 18 esquemas (`Esquema: …`, `I039`–`I056`) | `classic_engineering_recipes.sql` y DBC | Presentes en `dbc/Item.dbc` y en ambos parches raíz; el SQL también crea `item_dbc` y `item_template_locale` esES. Despliegue no verificado. |
| `spell_dbc` / `Spell.dbc` | `91000`–`91055`, `91056`–`91081` | 56 recetas nuevas de Ingeniería y 26 hechizos de uso de objetos | `classic_engineering_recipes.sql` y DBC | Presentes en `dbc/Spell.dbc` y en ambos parches de idioma; nombres/descripciones en `enUS` y `esES`. Despliegue no verificado. |
| `skilllineability_dbc` / `SkillLineAbility.dbc` | `30800`–`30855` | 56 filas de recetas de Ingeniería (línea `202`) | `classic_engineering_recipes.sql` y DBC | Presentes en `dbc/SkillLineAbility.dbc` y en ambos parches raíz. Despliegue no verificado. |
| `spellitemenchantment_dbc` / `SpellItemEnchantment.dbc` | `4200`–`4201` | 2 encantamientos permanentes de mira de Ingeniería (+5/+9 índice de crítico a distancia) | `classic_engineering_recipes.sql` y DBC | Presentes en `dbc/SpellItemEnchantment.dbc` y en ambos parches raíz; overlay de servidor en el SQL. Despliegue no verificado. |
| `creature_template` / `creature_template_model` / `creature_template_locale` | `90400` | Autómata de mantenimiento (`Maintenance Automaton`), NPC de invocación solo-reparación (`npcflag=4096`, modelo `14379`) | `classic_engineering_recipes.sql` | Fila de plantilla, modelo y locale esES definidos en SQL; reutiliza el modelo base del Robot de reparación de campo. Despliegue no verificado. |
| `item_template` / `item_dbc` / `Item.dbc` | `92900`–`92947`, `92948`–`92976` | 48 pergaminos nuevos de Encantamiento (`N01`–`N48`) y 29 fórmulas (`Fórmula: …`: `N31`–`N48` + 11 recuperaciones) | `classic_enchanting_recipes.sql` y DBC | Presentes en `dbc/Item.dbc` y en ambos parches raíz; el SQL también crea `item_dbc` y `item_template_locale` esES. Despliegue no verificado. |
| `spell_dbc` / `Spell.dbc` | `91100`–`91147`, `91148`–`91150` | 48 recetas nuevas de Encantamiento (efecto `53`) y 3 auras ocultas de poder de hechizo por escuela | `classic_enchanting_recipes.sql` y DBC | Presentes en `dbc/Spell.dbc` y en ambos parches de idioma; nombres/descripciones en `enUS` y `esES`. Despliegue no verificado. |
| `skilllineability_dbc` / `SkillLineAbility.dbc` | `30900`–`30947` | 48 filas de recetas de Encantamiento (línea `333`) | `classic_enchanting_recipes.sql` y DBC | Presentes en `dbc/SkillLineAbility.dbc` y en ambos parches raíz. Despliegue no verificado. |
| `spellitemenchantment_dbc` / `SpellItemEnchantment.dbc` | `4300`–`4347`, `4348`–`4361` | 48 encantamientos nuevos y 14 clones privados para efectos clásicos ajustados | `classic_enchanting_recipes.sql` y DBC | Presentes en `dbc/SpellItemEnchantment.dbc` y en ambos parches raíz; overlay de servidor en el SQL. Despliegue no verificado. |
| `item_template` / `item_dbc` / `Item.dbc` | `93104`–`93169` (`93100`–`93103` retirados) | 66 objetos de maestría de nivelación: 26 fabricados BoP (14 armaduras nuevas), 26 patrones BoP y 14 objetos de misión BoP | `classic_*_recipes.sql` y DBC | Presentes en `dbc/Item.dbc` y ambos parches raíz; SQL con `item_dbc` y `item_template_locale` esES; despliegue no verificado. |
| `spell_dbc` / `Spell.dbc` | `91204`–`91240` (`91200`–`91203` retirados) | 37 hechizos de maestría: 26 recetas (14 armaduras nuevas), 11 efectos/uso/proc (absorción, restauración de maná, elixir/frasco, trinquete y aceite/pergamino) | `classic_*_recipes.sql` y DBC | Presentes en `dbc/Spell.dbc` y ambos parches de idioma bilingües; nombres/descripciones en `enUS`/`esES`. |
| `skilllineability_dbc` / `SkillLineAbility.dbc` | `31002`–`31027` (`31000`–`31001` retirados) | 26 filas SLA de maestría (mínimo 150/225) | `classic_*_recipes.sql` y DBC | Presentes en `dbc/SkillLineAbility.dbc` y ambos parches raíz. |
| `spellitemenchantment_dbc` / `SpellItemEnchantment.dbc` | `4400`–`4401` | 2 encantamientos de arma de maestría (aceite temporal y pergamino permanente con `Flags=1`) | `classic_enchanting_recipes.sql` y DBC | Presentes en `dbc/SpellItemEnchantment.dbc` y ambos parches raíz; overlay de servidor en SQL. |
| `creature_template` / `creature_template_model` / `creature_template_locale` | `90500`–`90506` | 7 maestros neutrales de profesión (facciones 35, `npcflag=2`, modelos nativos) | `classic_*_recipes.sql` | Plantillas, modelos y locales esES definidos; posiciones exteriores candidatas pendientes de verificación visual con `.go creature`. |
| `creature.guid` (spawns) | `900100`–`900106` | 7 apariciones fijas de maestros neutrales | `classic_*_recipes.sql` | GUIDs fijos; verificar terreno/interacción en partida. |
| `quest_template` y tablas de misión | `91100`–`91120` | 21 misiones de maestría (7 breadcrumbs + 14 pruebas) con addons, relaciones, textos en/es y recompensas | `classic_*_recipes.sql` | Cadenas breadcrumb → tramo 1 → tramo 2; validación humana pendiente. |
| `creature_template` | `90200`–`90203` | Jinetes Oscuros vendedores de bandas | `raid_gear_vendor_npc.sql` | Plantillas y modelos definidos; visualización depende de display `90100` y DBC/cliente. |
| `creature_template` | `90210`–`90211` | Abraham West y Pancratius Ward, instructores de paladín Renegado | `forsaken_paladin.sql` | Modelos nativos `1583`/`1578`; usan `creature_default_trainer` 4 y 6. |
| `creature_template` | `90300`–`90325` | Jinetes Oscuros vendedores de mazmorras | `dungeon_gear_vendor_npc.sql` | Plantillas y modelos definidos; visualización depende de display `90100`. |
| `creature.guid` (spawns) | `900000`–`900003` | Apariciones de los cuatro vendedores de bandas | `raid_gear_vendor_npc.sql` | GUIDs fijos; colisión global con otros contenidos no demostrada. |
| `creature.guid` (spawns) | `900010`–`900035` | Apariciones de los 26 vendedores de mazmorras | `dungeon_gear_vendor_npc.sql` | GUIDs fijos; los comandos `.go creature` de validación están en `features/gear-vendors.md`. |
| `creature.guid` (spawns) | `5300690`–`5300691` | Apariciones de Abraham West (Brill) y Pancratius Ward (Camposanto) | `forsaken_paladin.sql` | GUIDs fijos con `creature_addon` asociado. |
| `CreatureDisplayInfo.dbc` / `CreatureDisplayInfoExtra.dbc` / `creature_template_model` | `90100` | Modelo del Jinete Oscuro | `raid_gear_vendor_npc.sql`, `dungeon_gear_vendor_npc.sql` y DBC | Presente en los DBC versionados; `DarkRider.blp` es específico de cliente regular/HD. Despliegue no verificado. |
| `gossip_menu`, `gossip_menu_option`, `npc_text` y locales | `92000`–`92003` | Diálogos/menús de vendedores de bandas | `raid_gear_vendor_npc.sql` | Dependencias referenciadas por el SQL; el alcance exacto por tabla debe comprobarse antes de reutilizar. |
| `gossip_menu`, `gossip_menu_option`, `npc_text` y locales | `92100`–`92125` | Diálogos/menús de vendedores de mazmorras | `dungeon_gear_vendor_npc.sql` | Dependencias referenciadas por el SQL; el alcance exacto por tabla debe comprobarse antes de reutilizar. |
| `quest_template` y tablas de misión | `91010`–`91016`, `91020`–`91024` | Cadena de Redención y cadena de arma de Lordaeron | `forsaken_paladin_quests.sql` | 12 misiones propias con relaciones, textos y recompensas definidos; validación humana en partida documentada para la fase 2.1. |
| `charstartoutfit_dbc` (overlay de servidor) | `9000`–`9001`, `9002`–`9005`, `9006`–`9015` | Atuendos iniciales de Paladín Renegado, Mago Orco/Brujo Troll y las cinco combinaciones de Cataclysm | `forsaken_paladin.sql`, `orc_mage_troll_warlock.sql`, `cata_race_class_combos.sql` | Overlay de servidor. El `CharStartOutfit.dbc` versionado usa las filas fuente base, no estos IDs de overlay. |
| `skillraceclassinfo_dbc` (overlay de servidor) | `200000`–`200001` | Cazador Gnomo: armas de fuego (`46`) y hachas (`44`) | `cata_race_class_combos.sql` | Overlay de servidor; ausentes del `SkillRaceClassInfo.dbc` versionado. No reutilizar sin comprobar el contrato de servidor. |
| `glyphproperties_dbc` / `GlyphProperties.dbc` | `9000` | Glifo menor de Desgarro mágico; `SpellID=90051` | `glyph_of_magical_rend.sql` y DBC | Presente en `dbc/GlyphProperties.dbc` (363 registros). |
| `skilllineability_dbc` / `SkillLineAbility.dbc` | `30000` | Receta de Inscripción `90053`, línea de habilidad `773` | `glyph_of_magical_rend.sql` y DBC | Presente en `dbc/SkillLineAbility.dbc`. |
| `spell_dbc` / `Spell.dbc` | `90000`–`90001` | Marca del talento Furia enfilada y aura de +20 % de daño físico | `single_minded_fury.sql` y DBC | Presentes en `dbc/Spell.dbc`; el comportamiento condicional lo implementa `mod-warrior-rework`. |
| `spell_dbc` / `Spell.dbc` | `90051`–`90053` | Aura pasiva del glifo, hechizo de aplicación y receta de Inscripción | `glyph_of_magical_rend.sql` y DBC | Presentes en `dbc/Spell.dbc`; también en los parches de idioma bilingües. |
| `spell_dbc` / `Spell.dbc` | `90060`–`90061` | Marca pasiva de Golpe de cruzado mejorado y perjuicio de vulnerabilidad Sagrada | `paladin_retribution_crusader_strike.sql` y DBC | Presentes en `dbc/Spell.dbc`; requieren `mod-paladin-rework`. |
| `talent_dbc` / `Talent.dbc` | `3000` | Talento Furia enfilada | `single_minded_fury.sql` y DBC | Presente en `dbc/Talent.dbc`; el árbol/columna y el rank están definidos en el SQL. |
| `item_extended_cost` / `ItemExtendedCost.dbc` | `93010`, `93050`, `93100`, `94005`, `94010`, `95010`, `95050`, `96005`, `96010`, `96050` | Precios de los catálogos de bandas | Referenciados por `raid_gear_vendor_item.sql`; DBC | Presentes en `dbc/ItemExtendedCost.dbc`; los valores resuelven los precios de la tabla de bandas. |
| `ItemExtendedCost.dbc` | `97010`–`97035` | Precio de 2 curiosidades para las 26 rutas de mazmorra | Referenciados por `dungeon_gear_vendor_item.sql`; DBC | Presentes en `dbc/ItemExtendedCost.dbc`; cada fila apunta a la curiosidad de su ruta. |
| `ItemExtendedCost.dbc` | `99035` | Precio de 10 curiosidades para las Riendas del Destrero de la Muerte | Referenciado por `dungeon_gear_vendor_item.sql` (vendedor `90325`) | Presente en `dbc/ItemExtendedCost.dbc`; única excepción de precio del catálogo de mazmorras. |
| `ItemExtendedCost.dbc` | `98010`–`98035`, `99010`–`99034` | Filas presentes en el DBC sin consumidor en el SQL propio revisado | `dbc/ItemExtendedCost.dbc` | Presentes en el DBC versionado: 5 y 10 curiosidades por ruta respectivamente, pero no usadas por los catálogos actuales. **No asumir que están libres ni reservadas.** |

<a id="bloques-reservados"></a>
### Bloques reservados (ADR-0008)

La política vigente es [`ADR-0008`](decisions/ADR-0008-custom-id-allocation-policy.md): cada feature nueva reserva un bloque contiguo por namespace, alineado (por defecto 100 IDs) y documentado antes de usarlo. Los huecos históricos no se rellenan ad hoc y los IDs retirados no se reutilizan. Las asignaciones existentes siguen en la tabla anterior; esta tabla registra los bloques nuevos.

| Dominio | Bloque | Propietario | Estado | Notas |
|---|---|---|---|---|
| `item_template` / `Item.dbc` | `92200-92399` | Classic Blacksmithing 1-300 | active | 152 IDs usados (`92200`–`92351`: 132 objetos fabricados/utilitarios y 20 planos endgame); cola `92352`–`92399` reservada para la feature. |
| `spell_dbc` / `Spell.dbc` | `90200-90399` | Classic Blacksmithing 1-300 | active | 145 IDs usados (`90200`–`90344`); cola `90345`–`90399` reservada para la feature. |
| `skilllineability_dbc` / `SkillLineAbility.dbc` | `30200-30399` | Classic Blacksmithing 1-300 | active | 132 IDs usados (`30200`–`30331`); cola `30332`–`30399` reservada para la feature. |
| `spellitemenchantment_dbc` / `SpellItemEnchantment.dbc` | `3900-3999` | Classic Blacksmithing 1-300 | active | 10 IDs usados (`3900`–`3909`); cola `3910`–`3999` reservada para la feature. |
| `item_template` / `Item.dbc` | `92400-92499` | Classic Jewelry 1-300 | active | 95 IDs usados (`92400`–`92494`: 74 objetos y 21 diseños); cola `92495`–`92499` reservada. |
| `spell_dbc` / `Spell.dbc` | `90400-90499` | Classic Jewelry 1-300 | active | 74 IDs usados (`90400`–`90473`); cola `90474`–`90499` reservada. |
| `skilllineability_dbc` / `SkillLineAbility.dbc` | `30400-30499` | Classic Jewelry 1-300 | active | 74 IDs usados (`30400`–`30473`); cola `30474`–`30499` reservada. |
| `itemlimitcategory_dbc` / `ItemLimitCategory.dbc` | `100-199` | Classic Jewelry 1-300 | active | 1 ID usado (`100`); bloque contiguo de 100 alineado al siguiente límite tras el máximo base `85`; cola `101`–`199` reservada. |
| `item_template` / `Item.dbc` | `92500-92599` | Classic Leatherworking 1-300 | active | 96 IDs usados (`92500`–`92595`: 74 objetos y 22 patrones); cola `92596`-`92599` reservada. |
| `spell_dbc` / `Spell.dbc` | `90500-90599` | Classic Leatherworking 1-300 | active | 85 IDs usados (`90500`–`90584`: 77 recetas y 8 hechizos de uso); cola `90585`-`90599` reservada. |
| `skilllineability_dbc` / `SkillLineAbility.dbc` | `30500-30599` | Classic Leatherworking 1-300 | active | 77 IDs usados (`30500`–`30576`); cola `30577`-`30599` reservada. |
| `spellitemenchantment_dbc` / `SpellItemEnchantment.dbc` | `4000-4099` | Classic Leatherworking 1-300 | active | 8 IDs usados (`4000`–`4007`); cola `4008`-`4099` reservada. |
| `item_template` / `Item.dbc` | `93000-93099` | Classic Leatherworking 1-300 endgame expansion | active | 6 IDs usados (`93000`–`93005`: 3 patrones y 3 objetos); cola `93006`-`93099` reservada. |
| `item_template` / `Item.dbc` | `92600-92699` | Classic Tailoring 1-300 | active | 97 IDs usados (`92600`–`92696`: 69 objetos y 28 patrones); cola `92697`-`92699` reservada. |
| `spell_dbc` / `Spell.dbc` | `90600-90699` | Classic Tailoring 1-300 | active | 78 IDs usados (`90600`–`90677`: 69 recetas y 9 hechizos de uso); cola `90678`-`90699` reservada. |
| `skilllineability_dbc` / `SkillLineAbility.dbc` | `30600-30699` | Classic Tailoring 1-300 | active | 69 IDs usados (`30600`–`30668`); cola `30669`-`30699` reservada. Las menciones SQL de `30647` son `displayid`/modelo de Peletería, no IDs de SLA. |
| `spellitemenchantment_dbc` / `SpellItemEnchantment.dbc` | `4100-4199` | Classic Tailoring 1-300 | active | 9 IDs usados (`4100`–`4108`); cola `4109`-`4199` reservada. Las menciones SQL de `4127`/`4180`/`4148` son displayid/coordenadas, no IDs de encantamiento. |
| `item_template` / `Item.dbc` | `92700-92799` | Classic Alchemy 1-300 | active | 75 IDs usados (`92700`–`92774`: 57 consumibles y 18 fórmulas); cola `92775`–`92799` reservada. |
| `spell_dbc` / `Spell.dbc` | `90800-90999` | Classic Alchemy 1-300 | active | 132 IDs usados (`90800`–`90931`: 57 recetas, 57 hechizos de uso y 18 clones privados de uso para objetos existentes ajustados); bloque de 200 alineado; cola `90932`–`90999` reservada. |
| `skilllineability_dbc` / `SkillLineAbility.dbc` | `30700-30799` | Classic Alchemy 1-300 | active | 57 IDs usados (`30700`–`30756`); cola `30757`–`30799` reservada. |
| `item_template` / `Item.dbc` | `92800-92899` | Classic Engineering 1-300 | active | 74 IDs usados (`92800`–`92873`: 56 objetos fabricados y 18 esquemas); cola `92874`–`92899` reservada. |
| `spell_dbc` / `Spell.dbc` | `91000-91099` | Classic Engineering 1-300 | active | 82 IDs usados (`91000`–`91081`: 56 recetas y 26 hechizos de uso); cola `91082`–`91099` reservada. Las menciones `91010`–`91024` son misiones de Paladín Renegado en otro namespace. |
| `skilllineability_dbc` / `SkillLineAbility.dbc` | `30800-30899` | Classic Engineering 1-300 | active | 56 IDs usados (`30800`–`30855`); cola `30856`–`30899` reservada. La mención `30804` en otros DBC es un valor de campo de Joyería, no un ID de SLA. |
| `spellitemenchantment_dbc` / `SpellItemEnchantment.dbc` | `4200-4299` | Classic Engineering 1-300 | active | 2 IDs usados (`4200`–`4201`); cola `4202`–`4299` reservada. |
| `creature_template` / `creature_template_model` / `creature_template_locale` | `90400-90499` | Classic Engineering 1-300 | active | 1 ID usado (`90400`, Autómata de mantenimiento); cola `90401`–`90499` reservada. La mención `90400` en `spell_dbc` de Joyería es otro namespace. |
| `item_template` / `Item.dbc` | `92900-92999` | Classic Enchanting 1-300 | active | 77 IDs usados (`92900`–`92976`: 48 pergaminos y 29 fórmulas); cola `92977`–`92999` reservada. |
| `spell_dbc` / `Spell.dbc` | `91100-91199` | Classic Enchanting 1-300 | active | 51 IDs usados (`91100`–`91150`: 48 recetas y 3 auras ocultas de escuela); cola `91151`–`91199` reservada. |
| `skilllineability_dbc` / `SkillLineAbility.dbc` | `30900-30999` | Classic Enchanting 1-300 | active | 48 IDs usados (`30900`–`30947`); cola `30948`–`30999` reservada. |
| `spellitemenchantment_dbc` / `SpellItemEnchantment.dbc` | `4300-4399` | Classic Enchanting 1-300 | active | 62 IDs usados (`4300`–`4361`: 48 encantamientos nuevos y 14 clones privados); cola `4362`–`4399` reservada. Las menciones SQL `4300`–`4399` son valores de material/objeto, no IDs de encantamiento. |
| `item_template` / `Item.dbc` | `93100-93199` | Classic profession mastery (leveling) | active | 66 IDs usados (`93104`–`93169`: 26 fabricados, 26 patrones, 14 objetos de misión); `93100`–`93103` retirados y no reutilizados; cola `93170`–`93199` reservada. `93100` también aparece como `ItemExtendedCost` en `raid_gear_vendor_item.sql` (namespace distinto). |
| `spell_dbc` / `Spell.dbc` | `91200-91299` | Classic profession mastery (leveling) | active | 37 IDs usados (`91204`–`91240`: 26 recetas, 11 efectos/uso/proc); `91200`–`91203` retirados y no reutilizados; cola `91241`–`91299` reservada. |
| `skilllineability_dbc` / `SkillLineAbility.dbc` | `31000-31099` | Classic profession mastery (leveling) | active | 26 IDs usados (`31002`–`31027`); `31000`–`31001` retirados y no reutilizados; cola `31028`–`31099` reservada. |
| `spellitemenchantment_dbc` / `SpellItemEnchantment.dbc` | `4400-4499` | Classic profession mastery (leveling) | active | 2 IDs usados (`4400`–`4401`); cola `4402`–`4499` reservada. |
| `creature_template` / `creature_template_model` / `creature_template_locale` | `90500-90599` | Classic profession mastery (leveling) | active | 7 IDs usados (`90500`–`90506`); cola `90507`–`90599` reservada. Las menciones SQL `90500`–`90506` en `spell_dbc` son otro namespace. |
| `creature.guid` (spawns) | `900100-900199` | Classic profession mastery (leveling) | active | 7 GUIDs usados (`900100`–`900106`); cola `900107`–`900199` reservada. |
| `quest_template` y tablas de misión | `91100-91199` | Classic profession mastery (leveling) | active | 21 IDs usados (`91100`–`91120`: 7 breadcrumbs y 14 pruebas); cola `91121`–`91199` reservada. Las menciones `91100` en `spell_dbc` de Encantamiento son otro namespace. |

`spell_group` no es un DBC ni tiene IDs propios nuevos: Alquimia añade 50 pertenencias a los grupos base `1`/`2` para los hechizos de uso `90857`–`90913` y los seis clones de elixir guardián en `90914`–`90931`, y 3 pertenencias de maestría más (`91215` en el grupo `2`; `91216` en los grupos `1` y `2`, total 53 filas); las recetas de botín de todas las profesiones no usan `conditions`. Se documentan en [`features/classic-alchemy-1-300.md`](features/classic-alchemy-1-300.md). Ingeniería añade 60 filas `trainer_spell`, 8 `npc_vendor` y 10 `creature_loot_template` sin condiciones; se documentan en [`features/classic-engineering-1-300.md`](features/classic-engineering-1-300.md). Encantamiento no añade `conditions` ni `spell_group`; añade 49 filas `trainer_spell` (plantillas 621/622/623), 12 `npc_vendor` y 17 `creature_loot_template`; se documentan en [`features/classic-enchanting-1-300.md`](features/classic-enchanting-1-300.md). Joyería añade 86 filas `trainer_spell` por tramos acumulativos (12/21/53). Peletería amplía sus patrones de botín a 15 (3 nuevos: Shazzrah, Vaelastrasz, Ouro) y Sastrería añade 6 patrones de botín y 3 de vendedor; se documentan en sus features.

Usa `python3 scripts/agent/check_custom_id.py suggest --domain <dominio> --size 100` para obtener un candidato y añade aquí la fila antes de implementar. Formato de fila (sustituye los marcadores por el dominio y el bloque reales):

```text
| `<dominio>` | `<inicio>`–`<fin>` | Mi feature | reserved | Motivo o referencia |
```

Formatos de rango aceptados por el checker: `` `90010`–`90035` ``, `` `90100-90199` `` o `90100-90199` sin backticks. Una fila con dominio o rango no reconocible genera un warning y no se ignora silenciosamente.

<a id="ids-externos"></a>
### Identificadores de módulos externos

Estos IDs pertenecen a módulos o a integraciones fuera del proyecto. El proyecto los consume o los modifica en algunos casos; no deben reasignarse como propios.

| Dominio / tabla | IDs o rangos | Propietario / uso | Fuente y relación |
|---|---|---|---|
| `creature_template` | `390011` | Character Services | `components/playerbots-ecosystem.md`; una fila observada en DEV el 2026-09-20. |
| `creature_template` | `190012` | Reagent Bank Account (NPC base del módulo) | `reagent_bank_npc.sql` modifica nombre, modelo, localización y añade 8 spawns de capital; no crea el NPC. Los spawns añadidos no usan GUIDs fijos propios. |
| `creature_template` | `601072` | MorphSummon (NPC base) | `components/modules.md`; propiedad del módulo, no revisado en DEV en esta consolidación. |
| `gossip_menu` / textos | `61072`–`61074` | MorphSummon | `components/modules.md`; datos del módulo. |
| `quest_template` | `66001`–`66018` (estado documentado; no reverificado) | Individual Progression: estado oculto de progresión; convención `66000 + estado` | Convención en `components/playerbots-ecosystem.md`; no es una asignación del proyecto y el número de filas observadas históricamente no reserva todo el rango. |
| `creature_template` / `gameobject_template` | `351000`–`351036`, `361000` (referencias conocidas) | Individual Progression Naxxramas 40; consumidos por `raid_gear_vendor_loot.sql` | `components/custom-world-sql.md`; la propiedad y el rango completo están en los datos del módulo. |
| `mod_morphsummon_felguard_weapon` (tabla de personaje) | Sin IDs numéricos propios documentados | MorphSummon | `components/modules.md`; tabla de persistencia del módulo. |

<a id="registros-modificados"></a>
### Registros existentes modificados

Estos IDs ya existían y no son asignaciones nuevas, pero están consumidos o alterados por SQL propio; un cambio futuro debe revisar su contrato.

| Dominio | IDs | Modificación | Fuente |
|---|---|---|---|
| `item_template` | `6975`, `6976`, `6977` | Tercera estadística: tipo `3` (agilidad), valor `11`. | `rebalance_items.sql` |
| `item_template` | `4430` | Calidad `3`, nivel de objeto `48`, `stat_value1=8`, `stat_value3=5`; no cambia tipos de estadística. | `rebalance_items.sql` |
| `item_template` | `6265` | `stackable=10` y `maxcount=40` para Fragmentos de alma. | `soul_shard_stacks.sql` |
| `item_template` / `conditions` | `46099`, `46100`, `46308`, `47101` | Se eliminan condiciones de progresión de Individual Progression para cuatro monturas raciales. | `remove_regular_mounts_ip_requisites.sql` |
| `spell` / `trainer_spell` | `33388`, `33391` | Nivel de aprendizaje 30 y 60 para monturas terrestres. | `ground_riding_override.sql` |
| `spell` | `12700`, `12781`, `12783`, `12784`, `12785`, `12284`, `12701`, `12702`, `12703`, `12704`, `12281`, `12812`, `12813`, `12814`, `12815` | Especializaciones de hachas/astas, mazas y espadas: `EquippedItemSubclass=42483`; textos enUS y esES actualizados. | `spells_override.sql` |
| `spell` / `trainer_spell` / `spell_script_names` | `35395` | Golpe de cruzado pasa a nivel 6, se añade a entrenadores y se vincula al script del módulo. | `paladin_retribution_crusader_strike.sql` |
| `talent_dbc` / `Talent.dbc` | `1823` | Fila existente del talento que otorgaba Golpe de cruzado: `SpellRank_1` cambia de `35395` a `90060`. | `paladin_retribution_crusader_strike.sql` y DBC |
| `quest_template` | `3086`, `3090`, `1506`, `1501`, `1504`, `10790` | Máscara racial ampliada a Orco/Troll (`130`) sin crear misiones nuevas. | `orc_mage_troll_warlock.sql` |
| `quest_template` | `3108`, `6074`, `6075`, `6076`, `6064`, `6084`, `6085`, `6086` | Máscara racial ampliada a Gnomo (`68`) para la cadena de cazador enano. | `cata_race_class_combos.sql` |
| `item_template` / `creature_loot_template` | `6184` en tabla de botín `1088` | Probabilidad fijada al 70 %. | `rebalance_drop_rate.sql` |
| `reference_loot_template` | 315 IDs de tabla; 2.512 filas de referencia | Probabilidades de referencias BoE multiplicadas por 5 con tope 100 %. | `increase_world_boe_drop_rate.sql` |
| `item_template` | `2844`, `2845`, `2847`, `7166`, `7955`, `3488`, `3471`, `33791`, `3474`, `3489`, `6730`, `2854`, `3487`, `2867`, `6731`, `3848`, `2848`, `5540`, `2849`, `2850`, `3490`, `3491`, `6733`, `3492`, `3851`, `3849`, `7914`, `3835`, `3852`, `3850`, `3844`, `3846`, `7917`, `12260`, `17704`, `3847`, `7963`, `7919`, `7921`, `7941`, `7925`, `7927`, `7942`, `7928`, `7945`, `7933`, `7935`, `7944`, `7936`, `7937`, `7946`, `7947`, `12416`, `11606`, `12415`, `12624`, `12772`, `12773`, `11605`, `12775`, `12418`, `12628`, `12779`, `12631`, `12419`, `12625`, `12792`, `12417`, `12610`, `12611`, `12420`, `12612`, `12636`, `12613`, `12614`, `12783` | 76 objetos existentes: estadísticas, daño/velocidad, armadura y/o resistencias ajustados; efectos de hechizo existentes conservados. | `classic_blacksmithing_rebalance.sql` |
| `spell_dbc` / `Spell.dbc` | `2662`, `2663`, `12260`, `2737`, `2738`, `3319`, `2739`, `8880`, `9983`, `2661`, `3293`, `3321`, `43549`, `3323`, `3324`, `3325`, `3294`, `8366`, `2664`, `3292`, `7817`, `8367`, `3491`, `2740`, `6517`, `2741`, `2742`, `3295`, `3296`, `9987`, `8368`, `2675`, `3297`, `3494`, `3492`, `9813`, `3495`, `3493`, `3508`, `3498`, `9820`, `15973`, `21913`, `3515`, `9916`, `9926`, `9993`, `9942`, `9950`, `9995`, `9952`, `9954`, `9997`, `10001`, `9968`, `10003`, `9972`, `10005`, `9974`, `9979`, `9980`, `10007`, `10009`, `10011`, `10013`, `10015`, `16645`, `15293`, `16648`, `16650`, `16967`, `16969`, `16970`, `16971`, `16654`, `16667`, `16980`, `16655`, `16656`, `16660`, `16984`, `16659`, `16664`, `16665`, `16725`, `16726`, `16728`, `16731`, `16732`, `16742`, `16744`, `16745`, `16988`, `16990`, `16992`, `16993`, `16994`, `16995` | 98 recetas existentes: array final de materiales y cantidades actualizado. | `classic_blacksmithing_rebalance.sql` y DBC |
| `item_template` / `Item.dbc` | `92312`–`92329` y `92350`–`92351` (fabricados) y `92330`–`92349` (planos) | 20 objetos épicos endgame de Herrería (11 placas, 3 escudos y 6 armas) y 20 planos `Planos: …`; los planos de vendedor son BoP y los de botín sin ligadura, todos visibles (`Flags=64`). | `classic_blacksmithing_recipes.sql` y DBC |
| `spell_dbc` / `Spell.dbc` | `90325`–`90344` | 20 recetas nuevas de Herrería endgame (habilidad 300); `EffectItemType_1` apunta a `92312`–`92329` y `92350`–`92351`. | `classic_blacksmithing_recipes.sql` y DBC |
| `skilllineability_dbc` / `SkillLineAbility.dbc` | `30312`–`30331` | 20 filas SLA de Herrería endgame (`MinSkillLineRank=300`, `Low=299`, `High=300`). | `classic_blacksmithing_recipes.sql` y DBC |
| `npc_vendor` | vendedores `12944`, `11536`, `15179`, `13278`, `14921` / planos `92330`–`92337`, `92348`–`92349` | 10 filas nuevas de venta de planos endgame BoP por reputación. | `classic_blacksmithing_recipes.sql` |
| `creature_loot_template` | jefes `12057`, `12056`, `12017`, `14020`, `11583`, `15348`, `15339`, `15509`, `15299`, `15276` / planos `92338`–`92347` | 10 filas nuevas de botín de planos endgame sin ligadura, sin `conditions` y con 30–35 % (BE18 cae al 35 % solo de Vek'lor). | `classic_blacksmithing_recipes.sql` |
| `creature_template` | `13278` | `npcflag=131` para habilitar a Duke Hydraxis como vendedor de Hydraxian Waterlords del plano `BE06`. | `classic_blacksmithing_rebalance.sql` |
| `creature_template` | `5511`, `10266`, `5564`, `5811`, `1300`, `3363`, `5499`, `3347`, `5518`, `3412`, `1317`, `3345`, `19778`, `19775` | `npcflag` actualizado a valor absoluto `83` (gossip 1 + questgiver 2 + trainer 16 + profession trainer 64) para habilitar los breadcrumbs de maestría y conservar la interacción completa de instructor. | `classic_*_rebalance.sql` (7 archivos) |
| `item_template` | `20906`, `21931`, `21932`, `20821`, `21934`, `20907`, `21933`, `20823`, `30419`, `31154`, `20909`, `20832`, `20954`, `20958`, `20960`, `21748`, `21760`, `30421`, `21763`, `21765`, `21754`, `21766`, `21790`, `21777`, `21778`, `29160`, `21784`, `21764` | 28 objetos existentes: solo estadísticas fijas; se conservan nombre, nivel, calidad, modelo, vinculación, requisitos, armadura, daño, efectos y propiedades aleatorias. | `classic_jewelry_rebalance.sql` |
| `spell_dbc` / `Spell.dbc` | `25493`, `26925`, `32259`, `26926`, `25283`, `26928`, `25490`, `32801`, `37818`, `25287`, `36523`, `38175`, `25305`, `25498`, `32807`, `25321`, `25612`, `32808`, `26872`, `26873`, `63743`, `26874`, `26875`, `26876`, `26878`, `26881`, `32809`, `26882`, `26896`, `26897`, `26900`, `26903`, `26906`, `26909`, `26910`, `26911`, `26912`, `26914` | 38 recetas existentes: array final de materiales y cantidades actualizado. | `classic_jewelry_rebalance.sql` y DBC |
| `creature_loot_template` | jefes `12118`, `11982`, `12259`, `12057`, `12264`, `12056` / objetos `92489`–`92494` | 6 filas nuevas de botín al 35 % (1 unidad) de diseños épicos de Joyería (Lucifron, Magmadar, Gehennas, Garr, Shazzrah y Baron Geddon). | `classic_jewelry_recipes.sql` |
| `npc_vendor` | vendedores `10856`, `10857`, `11536`, `12944`, `15179` / objetos `92474`–`92488` | 41 filas nuevas de venta de diseños raros de Joyería (no crean NPC nuevos). | `classic_jewelry_recipes.sql` |
| `item_template` | `2300`, `2307`, `2315`, `2317`, `4239`, `4243`, `4244`, `4246`, `4247`, `4249`, `4250`, `4254`, `4255`, `4256`, `4257`, `4258`, `4259`, `4260`, `5783`, `5961`, `5962`, `5964`, `5966`, `7280`, `7281`, `7352`, `7378`, `8185`, `8187`, `8189`, `8191`, `8198`, `8200`, `8201`, `8202`, `8203`, `8204`, `8205`, `8206`, `8207`, `8208`, `8209`, `15045`, `15046`, `15048`, `15049`, `15053`, `15054`, `15055`, `15068`, `15069`, `15070`, `15071`, `15072`, `15073`, `15075`, `15076`, `15077`, `15078`, `15079`, `15080`, `15081`, `15082`, `15084`, `15090`, `15091`, `15092`, `15093`, `15094`, `15095`, `15096`, `19688`, `19689`, `20295`, `20476`, `20477`, `20478`, `22759`, `22760`, `22761` | 80 objetos existentes: estadísticas fijas actualizadas desde el libro; `8187`, `8189`, `8198`, `8203` y `8205` pasan además a nivel 40. Se conservan armadura, resistencias, conjuntos y efectos. | `classic_leatherworking_rebalance.sql` |
| `spell_dbc` / `Spell.dbc` | `2160`, `3761`, `3772`, `3773`, `3775`, `3776`, `7135`, `10509`, `10511`, `10518`, `10525`, `10533`, `10542`, `10552`, `10554`, `10556`, `10564`, `10568`, `10570`, `19050`, `19052`, `19060`, `19064`, `19070`, `19072`, `19075`, `19077`, `19082`, `19088`, `19089`, `19091`, `19100`, `19102`, `19103`, `24124`, `24125`, `24654` | 37 recetas existentes: array final de materiales y cantidades actualizado. | `classic_leatherworking_rebalance.sql` y DBC |
| `creature_loot_template` | jefes `10440`, `11489`, `1853`, `10363`, `9017`, `11982`, `14507`, `12435`, `11983`, `15339`, `15510`, `15509`, `12264`, `13020`, `15517` / objetos `92574`–`92595`, `93000`–`93002` | 15 filas nuevas de botín de patrones de Peletería al 30 % (mazmorra) o 35 % (banda), una copia máxima; incluye `P075`–`P077` (Shazzrah, Vaelastrasz, Ouro). | `classic_leatherworking_recipes.sql` |
| `npc_vendor` | vendedores `11557`, `15179`, `10856`, `10857`, `12944`, `14921` / objetos `92574`–`92595` | 13 filas nuevas de venta de patrones de Peletería (no crean NPC nuevos). | `classic_leatherworking_recipes.sql` |
| `item_template` | `4343`, `6238`, `6241`, `4307`, `2572`, `6239`, `6240`, `2580`, `4308`, `2569`, `2578`, `4309`, `6242`, `4310`, `5542`, `4313`, `4311`, `4314`, `4316`, `6264`, `4318`, `5766`, `7048`, `5770`, `4322`, `7065`, `7051`, `4325`, `7055`, `7056`, `7057`, `4326`, `7059`, `7061`, `7063`, `9998`, `9999`, `10001`, `10007`, `10024`, `10026`, `10027`, `10029`, `10033`, `13856`, `13857`, `13858`, `13860`, `14100`, `14101`, `14103`, `14132`, `13864`, `13865`, `14104`, `14137`, `19056`, `13866`, `13867`, `14128`, `14130`, `14138`, `14139`, `14140`, `18409`, `18486`, `19059` | 67 objetos existentes: solo estadísticas fijas actualizadas desde el libro; se conservan armadura, resistencias, nivel, modelo, vinculación, conjuntos y efectos. | `classic_tailoring_rebalance.sql` |
| `spell_dbc` / `Spell.dbc` | `2395`, `3842`, `7633`, `3847`, `3850`, `7643`, `3852`, `8784`, `6693`, `8789`, `8774`, `6695`, `8793`, `8797`, `8802`, `12078`, `18405`, `18409`, `18415`, `18420`, `18439`, `18440`, `18444`, `18449`, `18446`, `18450`, `18447`, `18448`, `18452`, `18455`, `22869`, `22902`, `23665` | 33 recetas existentes: array final de materiales y cantidades actualizado. | `classic_tailoring_rebalance.sql` y DBC |
| `npc_vendor` | vendedores `2672`, `6568`, `11189`, `7940`, `11536`, `15293`, `12944`, `11557`, `14921` / objetos `92659`–`92687` | 22 filas nuevas de venta de patrones de Sastrería (18 de reputación y 4 neutrales; no crean NPC nuevos). | `classic_tailoring_recipes.sql` |
| `creature_loot_template` | jefes `12259`, `11583`, `14834`, `15340`, `15727`, `15989` / patrones `92679`, `92681`, `92683`, `92684`, `92686`, `92687` | 6 filas nuevas de botín de patrones de Sastrería al 35 %, sin ligadura y sin `conditions`, una copia máxima. | `classic_tailoring_recipes.sql` |
| `spell_dbc` / `Spell.dbc` | `2330`, `2329`, `7183`, `2331`, `2337`, `3170`, `3173`, `3171`, `3447`, `3177`, `3176`, `3450`, `7181`, `3452`, `3451`, `11448`, `11449`, `11450`, `11457`, `17553`, `17556`, `17570`, `17571`, `17573`, `17574`, `17575`, `17576`, `17577`, `17578`, `17580`, `17635`, `17636`, `17637` | 33 recetas existentes de Alquimia: array final de materiales y dosis (`EffectBasePoints_1`); 24 filas difieren del DBC base y 9 son actualizaciones no-op. | `classic_alchemy_rebalance.sql` y DBC |
| `item_template` | `118`, `858`, `929`, `1710`, `2455`, `3382`, `3385`, `3388`, `3389`, `3826`, `3827`, `3928`, `5997`, `6149`, `8951`, `13443`, `13444`, `13446`; `3830` | 18 objetos repuntados con `spellid_1` a clones privados de hechizo de uso `90914`–`90931`; `3830` (`R012`) actualiza `RequiredSkillRank=140`. | `classic_alchemy_rebalance.sql` |
| `spell_dbc` / `Spell.dbc` | `90914`–`90931` | 18 clones privados de los hechizos de uso base `439`, `673`, `437`, `440`, `3219`, `438`, `441`, `3220`, `3222`, `2024`, `2023`, `3223`, `11903`, `11349`, `4042`, `17530`, `17534`, `17531`: mismos campos que el hechizo base salvo el nuevo valor/rango de efecto (`EffectBasePoints_1`/`EffectDieSides_1`). Los hechizos base compartidos no se modifican. | `classic_alchemy_recipes.sql` y DBC |
| `skilllineability_dbc` / `SkillLineAbility.dbc` | IDs base de Alquimia de las 33 recetas de `R001`–`R033` (p. ej. `1377`, `1378`, `4178`, `1930`, `9941`, `9980`) | 33 filas existentes: `MinSkillLineRank` ajustado a la habilidad propuesta; umbrales de color y método de aprendizaje conservados; 30 filas difieren del DBC base. | `classic_alchemy_rebalance.sql` y DBC |
| `trainer_spell` | plantillas `611`, `612`, `613`; recetas `2331`, `2337`, `3170`, `3171`, `3173`, `3176`, `3177`, `3447`, `3450`, `3452`, `7181`, `11448`, `11449`, `11450`, `11457` | 15 actualizaciones absolutas de `ReqSkillRank` (26 filas de instructor acumulativas; `WHERE SpellId = <receta> AND TrainerId IN (611,612,613)`). | `classic_alchemy_rebalance.sql` |
| `spell_group` | grupos base `1`/`2`; hechizos `90857`–`90913`, clones `90915`, `90918`, `90921`, `90922`, `90925`, `90927` y maestría `91215`/`91216` | 53 filas nuevas de pertenencia (50 de batalla/guardián/frascos y clones de elixir guardián + 3 de maestría). | `classic_alchemy_recipes.sql` |
| `npc_vendor` | vendedores `11536`, `12944`, `15179`, `14921` / fórmulas `92757`–`92762`, `92769` | 7 filas nuevas de venta de fórmulas de Alquimia (no crean NPC nuevos). | `classic_alchemy_recipes.sql` |
| `creature_loot_template` | jefes `1853`, `10363`, `13280`, `11988`, `11982`, `13020`, `14509`, `15348`, `15339`, `14020`, `9019` / fórmulas `92763`–`92768`, `92770`–`92774` | 11 filas nuevas de botín de fórmulas de Alquimia (30–50 %, una copia máxima). | `classic_alchemy_recipes.sql` |
| `spell_dbc` / `Spell.dbc` | `3920`, `3924`, `3925`, `3930`, `3932`, `3934`, `3938`, `3942`, `3947`, `3955`, `3958`, `3962`, `3965`, `3972`, `3979`, `12589`, `12596`, `12599`, `12616`, `12621`, `19790`, `19791`, `19794`, `19795`, `19800`, `19814`, `19833`, `22704`, `22795` | 29 recetas existentes de Ingeniería: array final de materiales/dosis (`EffectBasePoints_1`, `EffectDieSides_1`); requisitos y efectos existentes conservados. | `classic_engineering_rebalance.sql` y DBC |
| `item_template` | `10518`, `18232` | Alineación de reutilización compartida: `10518` (Capa paracaídas) categoría `1199`/5 min; `18232` (Robot de reparación de campo 74A) `spellcategorycooldown_1=900000` (15 min). | `classic_engineering_rebalance.sql` |
| `trainer_spell` | plantillas `103`, `109`, `626`, `627`, `628`; recetas `91000`–`91055` | 60 filas nuevas de instructor (32 comunes por plantilla 626/627/628 y 6 de especialización en 103 Goblin/109 Gnomo); `ReqAbility1` `20222`/`20219` en las de rama. | `classic_engineering_recipes.sql` |
| `npc_vendor` | vendedores `11536`, `12944`, `15179`, `14921` / esquemas `92856`–`92861`, `92866`–`92867` | 8 filas nuevas de venta de esquemas de Ingeniería (no crean NPC nuevos). | `classic_engineering_recipes.sql` |
| `creature_loot_template` | jefes `8983`, `1853`, `10363`, `10997`, `11988`, `12057`, `14020`, `12017`, `15339`, `15348` / esquemas `92862`–`92865`, `92868`–`92873` | 10 filas nuevas de botín de esquemas de Ingeniería (30–50 %, una copia máxima). | `classic_engineering_recipes.sql` |
| `trainer_spell` | plantillas `621`, `622`, `623`; recetas `91100`–`91129` | 49 filas nuevas acumulativas (6 en 621, 13 en 622 y 30 en 623) con coste por tramo 100/500/2000/7500 cobre. | `classic_enchanting_recipes.sql` |
| `npc_vendor` | vendedores `11536`, `11557`, `12944`, `14921`, `15419` / fórmulas `92948`–`92953`, `92966`–`92976` | 12 filas nuevas de venta de fórmulas de Encantamiento (no crean NPC nuevos). | `classic_enchanting_recipes.sql` |
| `creature_loot_template` | jefes `1853`, `10363`, `10505`, `10813`, `11486`, `11502`, `11583`, `12118`, `13020`, `13280`, `14834`, `15263` / fórmulas `92954`–`92965`, `92966`–`92976` | 17 filas nuevas de botín al 30 % (una copia máxima, sin condiciones y con fórmulas sin ligadura). | `classic_enchanting_recipes.sql` |
| `spell_dbc` / `Spell.dbc` | `7457`, `7748`, `7771`, `7788`, `7745`, `13421`, `7857`, `7863`, `13485`, `13503`, `13607`, `13622`, `13644`, `13648`, `13663`, `13693`, `13700`, `13836`, `13858`, `13887`, `13917`, `13937`, `13941`, `13943`, `20015`, `20028`, `20035`, `20036`, `22750`, `25072`, `25073`, `25074`, `25078`, `25079`, `25080`, `25081`, `25082`, `25083`, `25084`, `25086` | 40 recetas clásicas existentes: materiales finales, `BaseLevel`, `EffectMiscValue_1` en 14 clones y descripciones en 15. Las filas base de `SpellItemEnchantment` no se mutan. | `classic_enchanting_rebalance.sql` y DBC |
| `skilllineability_dbc` / `SkillLineAbility.dbc` | IDs base de Encantamiento de las 40 recetas anteriores | 40 filas existentes: `MinSkillLineRank` ajustado al libro; curvas de color y método de aprendizaje conservados. | `classic_enchanting_rebalance.sql` y DBC |

<a id="solapamientos"></a>
### Solapamientos numéricos intencionados

Los siguientes números coinciden entre dominios distintos y no son colisiones:

- **`93000`–`93099`:** bloque de `item_template` de la expansión endgame de Peletería (usados `93000`–`93005`) frente a IDs de `ItemExtendedCost.dbc` `93010`/`93050`; son dominios distintos.
- **`90001`:** objeto Marca de Transfiguración y hechizo de bonificación de Furia enfilada. Son tablas/DBC distintos.
- **`90050` y `90051`–`90053`:** objeto de glifo y hechizos de glifo/receta; la vecindad numérica es deliberada y pertenece a dominios distintos.
- **`91001`–`91079` y `91010`–`91024`:** objetos de MorphSummon frente a misiones de paladín Renegado; tablas distintas.
- **`92060`–`92064`:** objetos de misión; no confundir con eventuales IDs de otras tablas aunque compartan prefijo.
- **`90200`–`90344`:** hechizos nuevos de Herrería clásica frente a IDs de `creature_template` `90200`–`90325` (vendedores Dark Rider); son dominios distintos y el solapamiento numérico es intencionado en el tramo `90200`–`90325`.
- **`90400`:** hechizo de receta de Joyería frente a plantilla de criatura `90400` (Autómata de mantenimiento de Ingeniería); son dominios distintos.
- **`91000`–`91081`:** hechizos nuevos de Ingeniería frente a objetos MorphSummon `91001`–`91079` y misiones de Paladín Renegado `91010`–`91024`; son dominios distintos.
- **`4300`–`4361`:** encantamientos nuevos/clones de `SpellItemEnchantment`; las menciones SQL en otros ficheros son valores numéricos de material/objeto y no filas de encantamiento.

- **`93100`–`93103` retirados y `93104`–`93169` usados:** objetos de maestría de nivelación frente a la mención `93100` de `ItemExtendedCost.dbc`/`raid_gear_vendor_item.sql`; son dominios distintos.
- **`91100`–`91120`:** misiones de maestría frente a hechizos de Encantamiento `91100`–`91150`; tablas distintas.
- **`90500`–`90506`:** plantillas de criaturas maestras frente a hechizos de Peletería `90500`–`90584`; dominios distintos.
No se debe inferir una colisión por compartir número, ni inferir que un número es libre porque no aparezca en otra tabla del mismo namespace.

<a id="huecos-reservas"></a>
### Huecos, reservas y política de asignación

- **La política aplicable es [`ADR-0008`](decisions/ADR-0008-custom-id-allocation-policy.md).** Los bloques nuevos se registran en [Bloques reservados](#bloques-reservados); los IDs existentes no se renumeran y los huecos históricos no se consideran libres por defecto.
- No hay IDs retirados documentados en las fuentes revisadas. Si se retira uno, debe registrarse en la tabla de bloques con estado `retired` y no reutilizarse silenciosamente.
- `92060`–`92064` están definidos en SQL de servidor pero **ausentes** de `dbc/Item.dbc` y de los parches raíz mientras ADR-0007 decisión 3 siga aplazada. No añadirlos al DBC/cliente sin revisar esa decisión.
- `98010`–`98035` y `99010`–`99034` están presentes en el DBC versionado pero no son consumidos por el SQL actual; su existencia no es una reserva ni una invitación a reutilizarlos.
- Los overlays `charstartoutfit_dbc` `9000`–`9015` y `skillraceclassinfo_dbc` `200000`–`200001` viven en tablas de overlay del servidor; no están en los DBC base versionados con esos IDs. No confundir overlay con DBC de cliente.
- El despliegue actual (DEV/producción) y la paridad exacta de los MPQ no se han revalidado en esta revisión.

<a id="procedimiento-alta"></a>
### Procedimiento de colisión y alta

Antes de asignar un ID o rango nuevo, sigue [`ADR-0008`](decisions/ADR-0008-custom-id-allocation-policy.md):

1. Identificar el **namespace exacto** (`item_template`, una tabla DBC concreta, `creature.guid`, `quest_template`, etc.) y si necesita contrato de servidor, cliente o ambos.
2. Obtener un bloque candidato con `python3 scripts/agent/check_custom_id.py suggest --domain <dominio> --size 100` y comprobarlo con `check --domain <dominio> --id <id>` o `--range <inicio>-<fin>`.
3. Si hay DEV disponible, repetir la comprobación con `--dev` y consultar las tablas afectadas y `manifest.txt`; una consulta ausente no prueba disponibilidad y los datos de módulos pueden cambiar al actualizarlos. Revisar también las menciones SQL/textuales que el checker marca para revisión.
4. Comprobar si el número está en la lista de solapamientos intencionados o en un rango de módulo externo antes de descartarlo. `NO EVIDENCE FOUND` no es una reserva global.
5. Registrar el bloque en [Bloques reservados](#bloques-reservados) antes de implementar. Al asignarlo, actualizar en el mismo cambio el SQL y `manifest.txt` si procede, el DBC/parche correspondiente, el documento de la característica, este inventario y las comprobaciones de `components/client-assets.md`.
6. Para recetas de profesión, usar el contrato de [`reference/profession-recipe-contract.md`](reference/profession-recipe-contract.md), validar con `scripts/agent/validate_profession_feature.py --spec scripts/agent/profession_specs/<feature>.json` y comprobar los MPQ con `scripts/mpq_tool.py` (`TABLE_OFFSET`, bloques sin cambios preservados, parches de idioma idénticos). Los solapamientos SQL/DBC y las columnas localizadas deben escribirse en el slot cliente real (`+6`) y en la columna etiquetada `*_Lang_esES` (`+9`).
7. Aplicar `scripts/apply-db-world.sh --validate`, aplicar dos veces en DEV cuando aplique y realizar la validación humana descrita por la característica. No declarar desplegado o validado en partida sin evidencia.

El checklist práctico de alta de monedas y NPC está en [`guides/adding-custom-content.md`](guides/adding-custom-content.md); las recetas completas están en [`WORKFLOW.md`](WORKFLOW.md).

<a id="mapa-documental"></a>
### Mapa de propiedad documental

| Asunto | Documento canónico |
|---|---|
| Catálogo de contenido, IDs agregados y reglas de colisión | Este documento |
| Política de asignación y retirada de IDs | [`decisions/ADR-0008-custom-id-allocation-policy.md`](decisions/ADR-0008-custom-id-allocation-policy.md) |
| Recetas operativas para agentes | [`WORKFLOW.md`](WORKFLOW.md) |
| Uso del toolkit WDBC | [`guides/dbc-toolkit.md`](guides/dbc-toolkit.md) |
| Contrato reutilizable de recetas de profesión y parches MPQ | [`reference/profession-recipe-contract.md`](reference/profession-recipe-contract.md) |
| Comportamiento y contratos de cada característica | [`features/README.md`](features/README.md) |
| Plantilla para nuevas fichas de característica | [`features/_TEMPLATE.md`](features/_TEMPLATE.md) |
| Checklist de cierre de una feature | [`guides/definition-of-done.md`](guides/definition-of-done.md) |
| Vendedores de bandas y mazmorras, incluida la validación de posiciones | [`features/gear-vendors.md`](features/gear-vendors.md) |
| Orden, dependencias y rerun del SQL world | [`components/custom-world-sql.md`](components/custom-world-sql.md) |
| Manifiesto SQL autoritativo | `data/sql/custom/db_world/manifest.txt` |
| Contrato de DBC, parches de cliente y addons | [`components/client-assets.md`](components/client-assets.md) |
| Módulos instalados y relaciones de compatibilidad | [`components/modules.md`](components/modules.md) |
| Catálogo detallado de esencias de MorphSummon | [`reference/morphsummon-essence-sources.md`](reference/morphsummon-essence-sources.md) |
| Checklist de alta de contenido | [`guides/adding-custom-content.md`](guides/adding-custom-content.md) |
| Riesgos y decisiones | [`debt/REGISTER.md`](debt/REGISTER.md), [`decisions/README.md`](decisions/README.md) |
