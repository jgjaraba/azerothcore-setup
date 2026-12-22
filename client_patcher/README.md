# Client Patcher

Aplicacion TUI nativa para activar y desactivar opciones graficas del cliente
WotLK. Los binarios son autonomos: **no necesitan Python ni
PowerShell/Bash** para ejecutarse.

Incluye:

- `patcher.exe` — binario **Windows amd64**.
- `patcher-linux-amd64` — binario **Linux amd64**.
- `src/` — codigo fuente Go (opcional para ejecutar; necesario solo para
  recompilar).

## Instalacion

Copia la carpeta `client_patcher/` completa a la raiz del cliente, junto a la
carpeta `Data/`:

```text
wow_335/
├─ Data/
└─ client_patcher/
   ├─ patcher.exe                (Windows)
   ├─ patcher-linux-amd64        (Linux)
   ├─ src/                       (codigo fuente)
   ├─ character_creatures/
   │  ├─ on/  (patch-A.mpq, patch-C.mpq, patch-Z.mpq)
   │  └─ off/ (patch-A.mpq, patch-Z.mpq)
   ├─ equipment/on/              (patch-G.mpq)
   ├─ interface/on/              (patch-I.mpq)
   ├─ sounds/on/                 (patch-S.mpq)
   ├─ spell_particle/on/         (patch-P.mpq)
   └─ world/on/                  (patch-B.mpq, patch-D.mpq, patch-E.mpq)
```

## Ejecucion

**Windows (doble clic o CMD):**

```bat
client_patcher\patcher.exe
```

Tambien puedes hacer doble clic directamente sobre `patcher.exe`.

**Linux (amd64):**

```bash
chmod +x client_patcher/patcher-linux-amd64
./client_patcher/patcher-linux-amd64
```

El patcher detecta automaticamente la raiz del cliente como la carpeta padre
de `client_patcher/` (donde esta `Data/`).

## Uso

| Tecla | Accion |
|---|---|
| `Espacio` / `Enter` | Activar o desactivar la opcion seleccionada |
| `↑` / `↓` o `W` / `S` | Cambiar la opcion seleccionada |
| `A` | Aplicar los cambios en `Data/` |
| `E` | Ver el detalle de errores de la ultima aplicacion |
| `R` | Recargar el estado real de `Data/` y los maestros desde disco |
| `H` | Mostrar la ayuda |
| `Q` / `Esc` | Salir |

Cierra el juego antes de aplicar cambios.

### Opciones

- **Personajes y criaturas HD** — `character_creatures/on/`: `patch-A.mpq`,
  `patch-C.mpq` y `patch-Z.mpq` HD. Al desactivar usa
  `character_creatures/off/` (`patch-A.mpq` clasico y `patch-Z.mpq` SD) y
  elimina `patch-C.mpq` de `Data/`.
- **Equipo y armas HD** — `equipment/on/patch-G.mpq`.
- **Interfaz HD** — `interface/on/patch-I.mpq`.
- **Sonidos y musica HD** — `sounds/on/patch-S.mpq`.
- **Efectos de hechizos HD** — `spell_particle/on/patch-P.mpq`.
- **Mundo y entornos HD** — `world/on/patch-B.mpq`, `patch-D.mpq` y
  `patch-E.mpq`.

### Como modifica `Data/`

- Los archivos de `client_patcher/<opcion>/on` son los maestros. Activar una
  opcion instala esos archivos en `Data/`.
- Si una opcion tiene carpeta `off/`, desactivarla instala los archivos de esa
  carpeta y elimina los archivos de `on/` que no esten en `off/`. Si no tiene
  `off/`, desactivarla elimina de `Data/` los parches de esa opcion.
- Se intenta usar **hard links** (instantaneos y sin duplicar espacio en
  disco). Si el sistema de archivos no los permite, se copia el archivo
  mostrando el progreso; en ese caso puede tardar y necesita espacio libre.
- Con hard links, `Data/patch-*.mpq` y el archivo maestro de `client_patcher/`
  comparten los mismos datos: editar o sobrescribir el parche de `Data/` en
  sitio tambien modifica el maestro (y viceversa). No edites los parches en
  sitio: si actualizas un maestro, reemplaza el archivo completo y vuelve a
  aplicar/recargar. El patcher nunca borra los maestros de `client_patcher/`.
- Los parches se validan mediante **SHA-256 completo**. La primera consulta de
  archivos muy grandes puede tardar; el resultado se guarda en
  `client_patcher/.patcher_cache.json` para acelerar las siguientes. La cache
  usa ruta + tamano + fecha de modificacion como clave: si un archivo se edita
  conservando exactamente tamano y fecha (p. ej. FAT/exFAT o herramientas que
  preservan timestamps), borra `.patcher_cache.json` para forzar un rehash.
  Se puede borrar sin problema; `--status` tambien puede escribirla.
- Al reemplazar un archivo maestro por una version nueva, pulsa `R` para que el
  patcher recargue la lista de archivos y sus tamanos antes de aplicar.
- No se tocan otros parches de `Data/` no gestionados por las opciones, como
  `patch-F`, `patch-H`, `patch-N` o los parches de locale
  `Data/enUS/patch-enUS-Z.mpq` y `Data/esES/patch-esES-Z.mpq` (asegurate de
  tener instalado el parche de locale correspondiente).

## Modo consulta

Para ver el estado sin modificar nada:

```powershell
client_patcher\patcher.exe --status
```

```bash
./client_patcher/patcher-linux-amd64 --status
```

Si se ejecuta el binario desde otra ubicacion, se puede indicar la raiz del
cliente:

```powershell
client_patcher\patcher.exe --client-root "C:\Juegos\wow_335_reforged" --status
```

## Recompilar desde el codigo fuente

Requiere Go 1.22 o superior. Desde `client_patcher/src/`:

**PowerShell:**

```powershell
$env:CGO_ENABLED = "0"
$env:GOOS = "windows"; $env:GOARCH = "amd64"
go build -trimpath -ldflags="-s -w" -o ..\patcher.exe .
$env:GOOS = "linux"
go build -trimpath -ldflags="-s -w" -o ..\patcher-linux-amd64 .
Remove-Item Env:CGO_ENABLED, Env:GOOS, Env:GOARCH
```

**Bash (Linux/macOS/Git Bash):**

```bash
CGO_ENABLED=0 GOOS=windows GOARCH=amd64 go build -trimpath -ldflags="-s -w" -o ../patcher.exe .
CGO_ENABLED=0 GOOS=linux   GOARCH=amd64 go build -trimpath -ldflags="-s -w" -o ../patcher-linux-amd64 .
```
