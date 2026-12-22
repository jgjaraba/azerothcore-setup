package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"sort"
	"strconv"
	"strings"
)

const (
	hashChunk = 4 * 1024 * 1024
	copyChunk = 4 * 1024 * 1024
)

type optionDef struct {
	Key  string
	Name string
	Desc string
}

var optionOrder = []string{
	"character_creatures",
	"equipment",
	"interface",
	"sounds",
	"spell_particle",
	"world",
}

var optionMeta = map[string]optionDef{
	"character_creatures": {
		"character_creatures",
		"Personajes y criaturas HD",
		"Modelos HD de personajes y criaturas.",
	},
	"equipment": {
		"equipment",
		"Equipo y armas HD",
		"Armaduras, armas y equipo HD.",
	},
	"interface": {
		"interface",
		"Interfaz HD",
		"Elementos de interfaz grafica HD.",
	},
	"sounds": {
		"sounds",
		"Sonidos y musica HD",
		"Efectos de sonido, voces y musica HD.",
	},
	"spell_particle": {
		"spell_particle",
		"Efectos de hechizos HD",
		"Efectos visuales y particulas de hechizos HD.",
	},
	"world": {
		"world",
		"Mundo y entornos HD",
		"Entornos, terrenos y decorados del mundo HD.",
	},
}

type PatchFile struct {
	Name   string
	Source string
	Size   int64
}

type OptionSpec struct {
	Key         string
	Name        string
	Description string
	OnFiles     []PatchFile
	OffFiles    []PatchFile
	OnNames     map[string]bool
	OffNames    map[string]bool
}

type OptionStatus struct {
	State string // "on", "off", "mixed"
}

type ApplyStats struct {
	Installed int
	Removed   int
	Skipped   int
	Linked    int
	Copied    int
	Errors    []string
}

type sigKey struct {
	Path  string
	Size  int64
	Mtime int64
}

type cacheEntry struct {
	Size   int64  `json:"size"`
	Mtime  int64  `json:"mtime"`
	SHA256 string `json:"sha256"`
}

var (
	sigCache      = map[sigKey]string{}
	diskCache     = map[string]cacheEntry{}
	cacheFilePath = ""
)

func configureCache(patcherDir string) {
	cacheFilePath = filepath.Join(patcherDir, ".patcher_cache.json")
	sigCache = map[sigKey]string{}
	diskCache = map[string]cacheEntry{}
	data, err := os.ReadFile(cacheFilePath)
	if err != nil {
		return
	}
	var loaded map[string]cacheEntry
	if err := json.Unmarshal(data, &loaded); err != nil {
		return
	}
	if loaded != nil {
		diskCache = loaded
	}
}

func saveCache() {
	if cacheFilePath == "" {
		return
	}
	data, err := json.Marshal(diskCache)
	if err != nil {
		return
	}
	tmp := cacheFilePath + "." + strconv.Itoa(os.Getpid()) + ".tmp"
	if err := os.WriteFile(tmp, data, 0644); err != nil {
		return
	}
	if err := os.Rename(tmp, cacheFilePath); err != nil {
		_ = os.Remove(tmp)
	}
}

func stateLabel(state string) string {
	switch state {
	case "on":
		return "ON"
	case "off":
		return "OFF"
	case "mixed":
		return "MIXTO"
	default:
		return strings.ToUpper(state)
	}
}

func statusMatchesDesired(status OptionStatus, wantOn bool) bool {
	return (wantOn && status.State == "on") || (!wantOn && status.State == "off")
}

func formatSize(size int64) string {
	value := float64(size)
	units := []string{"B", "KB", "MB", "GB", "TB"}
	for i, unit := range units {
		if value < 1024.0 || i == len(units)-1 {
			if i == 0 {
				return fmt.Sprintf("%d B", size)
			}
			return fmt.Sprintf("%.1f %s", value, unit)
		}
		value /= 1024.0
	}
	return fmt.Sprintf("%d B", size)
}

func patchFile(path string) (PatchFile, error) {
	info, err := os.Stat(path)
	if err != nil {
		return PatchFile{}, fmt.Errorf("no se pudo leer el archivo maestro %s: %w", path, err)
	}
	if !info.Mode().IsRegular() {
		return PatchFile{}, fmt.Errorf("no es un archivo regular: %s", path)
	}
	return PatchFile{Name: filepath.Base(path), Source: path, Size: info.Size()}, nil
}

func listFiles(dir string) ([]PatchFile, error) {
	entries, err := os.ReadDir(dir)
	if err != nil {
		return nil, err
	}
	type item struct {
		path string
		name string
	}
	var items []item
	for _, entry := range entries {
		name := entry.Name()
		if strings.HasPrefix(name, ".") {
			continue
		}
		path := filepath.Join(dir, name)
		info, err := os.Stat(path)
		if err != nil {
			return nil, fmt.Errorf("no se pudo leer %s: %w", path, err)
		}
		if info.Mode().IsRegular() {
			items = append(items, item{path, name})
		}
	}
	sort.Slice(items, func(i, j int) bool {
		return strings.ToLower(items[i].name) < strings.ToLower(items[j].name)
	})
	files := make([]PatchFile, 0, len(items))
	for _, it := range items {
		pf, err := patchFile(it.path)
		if err != nil {
			return nil, err
		}
		files = append(files, pf)
	}
	return files, nil
}

func loadOptions(patcherDir string) ([]OptionSpec, error) {
	var options []OptionSpec
	seen := map[string]string{}
	for _, key := range optionOrder {
		folder := filepath.Join(patcherDir, key)
		info, err := os.Stat(folder)
		if err != nil || !info.IsDir() {
			return nil, fmt.Errorf("falta la carpeta de opcion: %s", folder)
		}
		onDir := filepath.Join(folder, "on")
		if info, err := os.Stat(onDir); err != nil || !info.IsDir() {
			return nil, fmt.Errorf("falta la carpeta 'on' de la opcion %s: %s", key, onDir)
		}
		onFiles, err := listFiles(onDir)
		if err != nil {
			return nil, err
		}
		if len(onFiles) == 0 {
			return nil, fmt.Errorf("la carpeta 'on' de %s no contiene parches", key)
		}
		var offFiles []PatchFile
		offDir := filepath.Join(folder, "off")
		if info, err := os.Stat(offDir); err == nil && info.IsDir() {
			offFiles, err = listFiles(offDir)
			if err != nil {
				return nil, err
			}
		}
		onNames := map[string]bool{}
		offNames := map[string]bool{}
		for _, pf := range onFiles {
			onNames[pf.Name] = true
			if other, ok := seen[pf.Name]; ok && other != key {
				return nil, fmt.Errorf("el archivo %s esta definido en dos opciones: %s y %s", pf.Name, other, key)
			}
			seen[pf.Name] = key
		}
		for _, pf := range offFiles {
			offNames[pf.Name] = true
			if other, ok := seen[pf.Name]; ok && other != key {
				return nil, fmt.Errorf("el archivo %s esta definido en dos opciones: %s y %s", pf.Name, other, key)
			}
			seen[pf.Name] = key
		}
		meta := optionMeta[key]
		options = append(options, OptionSpec{
			Key:         key,
			Name:        meta.Name,
			Description: meta.Desc,
			OnFiles:     onFiles,
			OffFiles:    offFiles,
			OnNames:     onNames,
			OffNames:    offNames,
		})
	}
	return options, nil
}

func fileSignature(path string) (string, error) {
	info, err := os.Stat(path)
	if err != nil {
		return "", fmt.Errorf("no se pudo leer %s: %w", path, err)
	}
	key := sigKey{Path: path, Size: info.Size(), Mtime: info.ModTime().UnixNano()}
	if digest, ok := sigCache[key]; ok {
		return digest, nil
	}
	if entry, ok := diskCache[path]; ok &&
		entry.Size == info.Size() &&
		entry.Mtime == info.ModTime().UnixNano() &&
		entry.SHA256 != "" {
		sigCache[key] = entry.SHA256
		return entry.SHA256, nil
	}
	fh, err := os.Open(path)
	if err != nil {
		return "", fmt.Errorf("no se pudo leer %s: %w", path, err)
	}
	defer fh.Close()
	h := sha256.New()
	buf := make([]byte, hashChunk)
	if _, err := io.CopyBuffer(h, fh, buf); err != nil {
		return "", fmt.Errorf("no se pudo leer %s: %w", path, err)
	}
	digest := hex.EncodeToString(h.Sum(nil))
	sigCache[key] = digest
	diskCache[path] = cacheEntry{Size: info.Size(), Mtime: info.ModTime().UnixNano(), SHA256: digest}
	return digest, nil
}

func sameContent(target string, pf PatchFile) bool {
	targetInfo, err := os.Stat(target)
	if err != nil || !targetInfo.Mode().IsRegular() {
		return false
	}
	sourceInfo, err := os.Stat(pf.Source)
	if err != nil || !sourceInfo.Mode().IsRegular() {
		return false
	}
	if targetInfo.Size() != sourceInfo.Size() {
		return false
	}
	if os.SameFile(targetInfo, sourceInfo) {
		return true
	}
	targetDigest, err := fileSignature(target)
	if err != nil {
		return false
	}
	sourceDigest, err := fileSignature(pf.Source)
	if err != nil {
		return false
	}
	return targetDigest == sourceDigest
}

func pathExists(path string) bool {
	_, err := os.Stat(path)
	return err == nil
}

func inspectState(option OptionSpec, dataDir string) OptionStatus {
	onOK := len(option.OnFiles) > 0
	if onOK {
		for _, pf := range option.OnFiles {
			if !sameContent(filepath.Join(dataDir, pf.Name), pf) {
				onOK = false
				break
			}
		}
	}
	if onOK {
		for name := range option.OffNames {
			if !option.OnNames[name] && pathExists(filepath.Join(dataDir, name)) {
				onOK = false
				break
			}
		}
	}
	var offOK bool
	if len(option.OffFiles) > 0 {
		offOK = true
		for _, pf := range option.OffFiles {
			if !sameContent(filepath.Join(dataDir, pf.Name), pf) {
				offOK = false
				break
			}
		}
		if offOK {
			for name := range option.OnNames {
				if !option.OffNames[name] && pathExists(filepath.Join(dataDir, name)) {
					offOK = false
					break
				}
			}
		}
	} else {
		offOK = true
		for name := range option.OnNames {
			if pathExists(filepath.Join(dataDir, name)) {
				offOK = false
				break
			}
		}
	}
	if onOK {
		return OptionStatus{State: "on"}
	}
	if offOK {
		return OptionStatus{State: "off"}
	}
	return OptionStatus{State: "mixed"}
}

func writeAll(w io.Writer, data []byte) error {
	for len(data) > 0 {
		n, err := w.Write(data)
		if n > 0 {
			data = data[n:]
		}
		if err != nil {
			return err
		}
		if n == 0 {
			return io.ErrShortWrite
		}
	}
	return nil
}

var linkFile = os.Link

func evictPath(path string) {
	delete(diskCache, path)
	for key := range sigCache {
		if key.Path == path {
			delete(sigCache, key)
		}
	}
}

func installFile(source, target string, copyProgress func(done, total int64)) (string, error) {
	if err := os.MkdirAll(filepath.Dir(target), 0755); err != nil {
		return "", err
	}
	tmp := filepath.Join(filepath.Dir(target), "."+filepath.Base(target)+".patcher-"+strconv.Itoa(os.Getpid())+".tmp")
	_ = os.Remove(tmp)
	cleanup := true
	defer func() {
		if cleanup {
			_ = os.Remove(tmp)
		}
	}()

	if err := linkFile(source, tmp); err == nil {
		if err := os.Rename(tmp, target); err != nil {
			return "", err
		}
		cleanup = false
		evictPath(target)
		return "linked", nil
	}
	_ = os.Remove(tmp)

	src, err := os.Open(source)
	if err != nil {
		return "", err
	}
	sourceInfo, err := src.Stat()
	if err != nil {
		_ = src.Close()
		return "", err
	}
	dst, err := os.OpenFile(tmp, os.O_WRONLY|os.O_CREATE|os.O_TRUNC, 0644)
	if err != nil {
		_ = src.Close()
		return "", err
	}
	h := sha256.New()
	buf := make([]byte, copyChunk)
	var done int64
	total := sourceInfo.Size()
	var copyErr error
	for {
		n, rerr := src.Read(buf)
		if n > 0 {
			if err := writeAll(dst, buf[:n]); err != nil {
				copyErr = err
				break
			}
			_, _ = h.Write(buf[:n])
			done += int64(n)
			if copyProgress != nil {
				copyProgress(done, total)
			}
		}
		if rerr == io.EOF {
			break
		}
		if rerr != nil {
			copyErr = rerr
			break
		}
	}
	closeErr := dst.Close()
	_ = src.Close()
	if copyErr != nil {
		return "", copyErr
	}
	if closeErr != nil {
		return "", closeErr
	}
	if done != total {
		return "", fmt.Errorf("copia incompleta de %s: %d de %d bytes", source, done, total)
	}
	afterInfo, err := os.Stat(source)
	if err != nil {
		return "", fmt.Errorf("no se pudo verificar el archivo maestro %s: %w", source, err)
	}
	if afterInfo.Size() != sourceInfo.Size() || !afterInfo.ModTime().Equal(sourceInfo.ModTime()) {
		return "", fmt.Errorf("el archivo maestro %s cambio durante la copia", source)
	}
	if err := os.Rename(tmp, target); err != nil {
		return "", err
	}
	cleanup = false
	digest := hex.EncodeToString(h.Sum(nil))
	for _, path := range []string{source, target} {
		info, err := os.Stat(path)
		if err != nil {
			continue
		}
		key := sigKey{Path: path, Size: info.Size(), Mtime: info.ModTime().UnixNano()}
		sigCache[key] = digest
		diskCache[path] = cacheEntry{Size: info.Size(), Mtime: info.ModTime().UnixNano(), SHA256: digest}
	}
	return "copied", nil
}

func sortedNames(m map[string]bool) []string {
	names := make([]string, 0, len(m))
	for name := range m {
		names = append(names, name)
	}
	sort.Strings(names)
	return names
}

func applyOptions(
	options []OptionSpec,
	desired map[string]bool,
	dataDir string,
	progress func(string),
	copyProgress func(string, int64, int64),
) ApplyStats {
	stats := ApplyStats{}
	for _, option := range options {
		wantOn, ok := desired[option.Key]
		if !ok {
			wantOn = true
		}
		desiredFiles := option.OffFiles
		var removalNames []string
		if wantOn {
			desiredFiles = option.OnFiles
			for _, name := range sortedNames(option.OffNames) {
				if !option.OnNames[name] {
					removalNames = append(removalNames, name)
				}
			}
		} else {
			for _, name := range sortedNames(option.OnNames) {
				if !option.OffNames[name] {
					removalNames = append(removalNames, name)
				}
			}
		}
		for _, pf := range desiredFiles {
			target := filepath.Join(dataDir, pf.Name)
			if sameContent(target, pf) {
				stats.Skipped++
				continue
			}
			if progress != nil {
				progress(fmt.Sprintf("%s: %s", option.Name, pf.Name))
			}
			var cp func(int64, int64)
			if copyProgress != nil {
				name := pf.Name
				cp = func(done, total int64) {
					copyProgress(name, done, total)
				}
			}
			how, err := installFile(pf.Source, target, cp)
			if err != nil {
				stats.Errors = append(stats.Errors, fmt.Sprintf("%s/%s: %v", option.Key, pf.Name, err))
				continue
			}
			stats.Installed++
			if how == "linked" {
				stats.Linked++
			} else {
				stats.Copied++
			}
		}
		for _, name := range removalNames {
			target := filepath.Join(dataDir, name)
			if _, err := os.Stat(target); err != nil {
				if errors.Is(err, os.ErrNotExist) {
					continue
				}
				stats.Errors = append(stats.Errors, fmt.Sprintf("%s/%s: %v", option.Key, name, err))
				continue
			}
			if progress != nil {
				progress(fmt.Sprintf("%s: quitar %s", option.Name, name))
			}
			if err := os.Remove(target); err != nil {
				stats.Errors = append(stats.Errors, fmt.Sprintf("%s/%s: %v", option.Key, name, err))
				continue
			}
			evictPath(target)
			stats.Removed++
		}
	}
	sigCache = map[sigKey]string{}
	saveCache()
	return stats
}

func clip(text string, width int) string {
	if width <= 0 {
		return ""
	}
	runes := []rune(text)
	if len(runes) <= width {
		return text
	}
	if width <= 3 {
		return string(runes[:width])
	}
	return string(runes[:width-3]) + "..."
}

func describeFiles(files []PatchFile, dataDir string) string {
	if len(files) == 0 {
		return "quita sus parches de Data/"
	}
	parts := make([]string, 0, len(files))
	for _, pf := range files {
		target := "pendiente"
		if sameContent(filepath.Join(dataDir, pf.Name), pf) {
			target = "OK"
		}
		parts = append(parts, fmt.Sprintf("%s (%s, %s)", pf.Name, formatSize(pf.Size), target))
	}
	return strings.Join(parts, ", ")
}

type style struct {
	enabled bool
}

func (s style) wrap(code, text string) string {
	if !s.enabled {
		return text
	}
	return "\x1b[" + code + "m" + text + "\x1b[0m"
}
func (s style) bold(t string) string    { return s.wrap("1", t) }
func (s style) dim(t string) string     { return s.wrap("2", t) }
func (s style) green(t string) string   { return s.wrap("32", t) }
func (s style) yellow(t string) string  { return s.wrap("33", t) }
func (s style) red(t string) string     { return s.wrap("31", t) }
func (s style) cyan(t string) string    { return s.wrap("36", t) }
func (s style) inverse(t string) string { return s.wrap("7", t) }

func terminalWidth() int {
	w, _ := terminalSize()
	if w < 78 {
		w = 78
	}
	if w > 120 {
		w = 120
	}
	return w
}

func drawScreen(
	options []OptionSpec,
	statuses map[string]OptionStatus,
	desired map[string]bool,
	selected int,
	message string,
	messageError bool,
	dataDir, clientRoot, patcherDir string,
	st style,
) {
	width := terminalWidth()
	nameWidth := 42
	for _, o := range options {
		if n := len([]rune(o.Name)) + 2; n > nameWidth {
			nameWidth = n
		}
	}
	if nameWidth > 42 {
		nameWidth = 42
	}
	var b strings.Builder
	b.WriteString(st.bold(clip(" CLIENT PATCHER - WotLK by josegj", width)) + "\r\n")
	b.WriteString(clip(" Cliente: "+clientRoot, width) + "\r\n")
	b.WriteString(clip(" Maestro: "+patcherDir, width) + "\r\n")
	b.WriteString(strings.Repeat("=", width) + "\r\n\r\n")
	for idx, option := range options {
		status := statuses[option.Key]
		check := " "
		if desired[option.Key] {
			check = "x"
		}
		cursor := " "
		if idx == selected {
			cursor = ">"
		}
		marker := " "
		if !statusMatchesDesired(status, desired[option.Key]) {
			marker = "*"
		}
		name := clip(option.Name, nameWidth)
		label := stateLabel(status.State)
		plain := fmt.Sprintf(" %s [%s] %-*s %-6s %s", cursor, check, nameWidth, name, label, marker)
		if idx == selected {
			b.WriteString(st.inverse(clip(plain, width)) + "\r\n")
		} else if st.enabled {
			var coloredStatus string
			switch status.State {
			case "on":
				coloredStatus = st.green(fmt.Sprintf("%-6s", label))
			case "mixed":
				coloredStatus = st.yellow(fmt.Sprintf("%-6s", label))
			default:
				coloredStatus = st.dim(fmt.Sprintf("%-6s", label))
			}
			b.WriteString(fmt.Sprintf(" %s [%s] %-*s %s %s\r\n", cursor, check, nameWidth, name, coloredStatus, marker))
		} else {
			b.WriteString(clip(plain, width) + "\r\n")
		}
	}
	option := options[selected]
	b.WriteString("\r\n" + strings.Repeat("-", width) + "\r\n")
	b.WriteString(st.bold(clip(" "+option.Name, width)) + "\r\n")
	b.WriteString(clip("  "+option.Description, width) + "\r\n")
	b.WriteString(clip("  ON  : "+describeFiles(option.OnFiles, dataDir), width) + "\r\n")
	b.WriteString(clip("  OFF : "+describeFiles(option.OffFiles, dataDir), width) + "\r\n")
	b.WriteString(strings.Repeat("=", width) + "\r\n")
	b.WriteString(clip(" Espacio/Enter: cambiar | A: aplicar | R: recargar | H: ayuda | Q: salir", width) + "\r\n")
	if message != "" {
		msg := clip(" "+message, width)
		if messageError {
			b.WriteString(st.red(msg) + "\r\n")
		} else {
			b.WriteString(st.cyan(msg) + "\r\n")
		}
	} else {
		pending := 0
		for _, o := range options {
			if !statusMatchesDesired(statuses[o.Key], desired[o.Key]) {
				pending++
			}
		}
		if pending > 0 {
			b.WriteString(st.yellow(clip(fmt.Sprintf(" Cambios pendientes: %d", pending), width)) + "\r\n")
		} else {
			b.WriteString(st.dim(clip(" Sin cambios pendientes", width)) + "\r\n")
		}
	}
	_, rows := terminalSize()
	maxLines := rows - 1
	if maxLines < 1 {
		maxLines = 30
	}
	lines := strings.Split(b.String(), "\r\n")
	if len(lines) > maxLines {
		lines = lines[:maxLines]
	}
	fmt.Fprint(os.Stdout, "\x1b[2J\x1b[H")
	for _, line := range lines {
		fmt.Fprint(os.Stdout, line+"\r\n")
	}
}

func drawHelp(st style) {
	width := terminalWidth()
	lines := []string{
		st.bold(" AYUDA - Client Patcher"),
		strings.Repeat("=", width),
		" Espacio/Enter: activa o desactiva la opcion seleccionada.",
		" Flechas o W/S: mueve la seleccion.",
		" A: aplica el estado seleccionado en Data/ (solo cambia archivos",
		"    gestionados por estas opciones).",
		" E: muestra el detalle de errores de la ultima aplicacion.",
		" R: recarga el estado real y los maestros desde disco.",
		" H: muestra esta ayuda. Q/Esc: sale.",
		"",
		" Como funciona:",
		" - client_patcher/<opcion>/on contiene los parches maestros que se",
		"   activan. Si existe off, se usan esos archivos al desactivar.",
		" - Los parches se enlazan (hard link) en Data/ si es posible; si no,",
		"   se copian mostrando progreso (puede tardar y ocupar espacio).",
		" - Al desactivar una opcion sin carpeta off se eliminan sus parches",
		"   de Data/, pero los maestros de client_patcher no se borran.",
		" - Con hard links, editar un parche en Data/ modifica el maestro;",
		"   reemplaza archivos completos en lugar de editarlos en sitio.",
		" - No se tocan parches ajenos (patch-F, patch-H, patch-N, locale",
		"   enUS/esES, etc.).",
		" - Cierra el juego antes de aplicar cambios.",
		"",
		" Pulsa cualquier tecla para volver...",
	}
	fmt.Fprint(os.Stdout, "\x1b[2J\x1b[H")
	for _, line := range lines {
		fmt.Fprint(os.Stdout, clip(line, width)+"\r\n")
	}
}

func wrapText(text string, width int) []string {
	if width <= 0 {
		width = 78
	}
	runes := []rune(text)
	if len(runes) == 0 {
		return []string{""}
	}
	var out []string
	for len(runes) > width {
		out = append(out, string(runes[:width]))
		runes = runes[width:]
	}
	out = append(out, string(runes))
	return out
}

func drawErrorScreen(errs []string, st style) {
	width := terminalWidth()
	lines := []string{
		st.bold(" ERRORES AL APLICAR"),
		strings.Repeat("=", width),
	}
	for _, er := range errs {
		for _, line := range wrapText(" - "+er, width) {
			lines = append(lines, line)
		}
	}
	lines = append(lines, "", " Pulsa una tecla para volver...")
	fmt.Fprint(os.Stdout, "\x1b[2J\x1b[H")
	for _, line := range lines {
		fmt.Fprint(os.Stdout, clip(line, width)+"\r\n")
	}
}

func runTUI(options []OptionSpec, dataDir, clientRoot, patcherDir string, initialStatuses map[string]OptionStatus) error {
	if !terminalIsTerminal() {
		return errors.New("este modo necesita una terminal interactiva. Usa --status para consultar el estado sin modificar archivos")
	}
	restore, err := setupTerminal()
	if err != nil {
		return err
	}
	defer restore()
	_, _ = fmt.Fprint(os.Stdout, "\x1b[?1049h\x1b[?25l")
	defer fmt.Fprint(os.Stdout, "\x1b[?25h\x1b[?1049l")

	st := style{enabled: os.Getenv("NO_COLOR") == ""}
	statuses := map[string]OptionStatus{}
	desired := map[string]bool{}
	for _, o := range options {
		status, ok := initialStatuses[o.Key]
		if !ok {
			status = inspectState(o, dataDir)
		}
		statuses[o.Key] = status
		desired[o.Key] = status.State != "off"
	}
	selected := 0
	message := ""
	messageError := false
	lastErrors := []string{}
	for {
		drawScreen(options, statuses, desired, selected, message, messageError, dataDir, clientRoot, patcherDir, st)
		key, err := readKey()
		if err != nil {
			return err
		}
		if key == "" {
			continue
		}
		switch key {
		case "up", "w", "W", "k", "K":
			if selected > 0 {
				selected--
			}
			message = ""
		case "down", "s", "S", "j", "J":
			if selected < len(options)-1 {
				selected++
			}
			message = ""
		case " ", "enter":
			option := options[selected]
			desired[option.Key] = !desired[option.Key]
			message = ""
		case "a", "A":
			width := terminalWidth()
			_, _ = fmt.Fprint(os.Stdout, "\x1b[2J\x1b[H")
			_, _ = fmt.Fprint(os.Stdout, st.bold(" Aplicando cambios...")+"\r\n\r\n")
			progress := func(text string) {
				_, _ = fmt.Fprint(os.Stdout, "\x1b[2K\r "+clip(" "+text, width-1))
			}
			copyProg := func(name string, done, total int64) {
				pct := 100
				if total > 0 {
					pct = int(done * 100 / total)
				}
				line := fmt.Sprintf(" Copiando %s: %s / %s (%d%%)", name, formatSize(done), formatSize(total), pct)
				_, _ = fmt.Fprint(os.Stdout, "\x1b[2K\r "+clip(line, width-1))
			}
			stats := applyOptions(options, desired, dataDir, progress, copyProg)
			if reloaded, reloadErr := loadOptions(patcherDir); reloadErr == nil {
				options = reloaded
				if selected >= len(options) {
					selected = len(options) - 1
				}
			}
			for _, o := range options {
				statuses[o.Key] = inspectState(o, dataDir)
			}
			message = fmt.Sprintf(
				"Aplicado: %d instalados (%d enlazados, %d copiados), %d eliminados, %d sin cambios",
				stats.Installed, stats.Linked, stats.Copied, stats.Removed, stats.Skipped,
			)
			if len(stats.Errors) > 0 {
				lastErrors = append([]string{}, stats.Errors...)
				message += fmt.Sprintf("; %d error(es) - pulsa E para ver el detalle", len(stats.Errors))
				messageError = true
				drawErrorScreen(lastErrors, st)
				_, _ = readKey()
			} else {
				lastErrors = []string{}
				messageError = false
			}
		case "e", "E":
			if len(lastErrors) > 0 {
				drawErrorScreen(lastErrors, st)
				_, _ = readKey()
				message = ""
			} else {
				message = "No hay errores de la ultima aplicacion"
				messageError = false
			}
		case "r", "R":
			reloaded, err := loadOptions(patcherDir)
			if err != nil {
				message = fmt.Sprintf("Error al recargar maestros: %v", err)
				messageError = true
			} else {
				options = reloaded
				statuses = map[string]OptionStatus{}
				desired = map[string]bool{}
				for _, o := range options {
					status := inspectState(o, dataDir)
					statuses[o.Key] = status
					desired[o.Key] = status.State != "off"
				}
				if selected >= len(options) {
					selected = len(options) - 1
				}
				lastErrors = []string{}
				message = "Estado y maestros recargados desde disco"
				messageError = false
			}
		case "h", "H", "?":
			drawHelp(st)
			_, _ = readKey()
			message = ""
		case "q", "Q", "escape", "quit":
			dirty := false
			for _, o := range options {
				if !statusMatchesDesired(statuses[o.Key], desired[o.Key]) {
					dirty = true
					break
				}
			}
			if dirty {
				_, _ = fmt.Fprint(os.Stdout, "\x1b[2K\r Hay cambios sin aplicar. Salir sin aplicar? [s/N] ")
				answer, err := readKey()
				if err != nil {
					return err
				}
				if strings.ToLower(answer) != "s" && strings.ToLower(answer) != "y" {
					message = "Salida cancelada"
					continue
				}
			}
			return nil
		}
	}
}

func printStatus(options []OptionSpec, statuses map[string]OptionStatus, dataDir, clientRoot string) {
	fmt.Printf("Cliente: %s\n", clientRoot)
	fmt.Printf("Data:    %s\n", dataDir)
	fmt.Println()
	for _, option := range options {
		status := statuses[option.Key]
		fmt.Printf("[%-5s] %s - %s\n", stateLabel(status.State), option.Key, option.Name)
		fmt.Printf("        ON : %s\n", describeFiles(option.OnFiles, dataDir))
		fmt.Printf("        OFF: %s\n", describeFiles(option.OffFiles, dataDir))
	}
}

func executableDir() (string, error) {
	exe, err := os.Executable()
	if err != nil {
		return "", err
	}
	if resolved, err := filepath.EvalSymlinks(exe); err == nil {
		exe = resolved
	}
	return filepath.Dir(exe), nil
}

func run(args []string) int {
	fs := flag.NewFlagSet("patcher", flag.ContinueOnError)
	clientRootFlag := fs.String("client-root", "", "Raiz del cliente (por defecto: carpeta padre de client_patcher).")
	statusFlag := fs.Bool("status", false, "Muestra el estado de las opciones y sale sin modificar nada.")
	if err := fs.Parse(args); err != nil {
		if errors.Is(err, flag.ErrHelp) {
			return 0
		}
		return 2
	}
	patcherDir, err := executableDir()
	if err != nil {
		fmt.Fprintf(os.Stderr, "Error: no se pudo determinar la carpeta del patcher: %v\n", err)
		return 1
	}
	clientRoot := filepath.Dir(patcherDir)
	if *clientRootFlag != "" {
		abs, err := filepath.Abs(*clientRootFlag)
		if err != nil {
			fmt.Fprintf(os.Stderr, "Error: ruta de cliente invalida: %v\n", err)
			return 1
		}
		clientRoot = abs
	}
	dataDir := filepath.Join(clientRoot, "Data")
	if info, err := os.Stat(dataDir); err != nil || !info.IsDir() {
		fmt.Fprintf(os.Stderr, "Error: no se encontro la carpeta Data del cliente en %s. Copia client_patcher a la raiz del cliente.\n", dataDir)
		return 1
	}
	configureCache(patcherDir)
	defer saveCache()
	options, err := loadOptions(patcherDir)
	if err != nil {
		fmt.Fprintf(os.Stderr, "Error: %v\n", err)
		return 1
	}
	if *statusFlag {
		statuses := map[string]OptionStatus{}
		for _, o := range options {
			statuses[o.Key] = inspectState(o, dataDir)
		}
		printStatus(options, statuses, dataDir, clientRoot)
		return 0
	}
	if !terminalIsTerminal() {
		fmt.Fprintln(os.Stderr, "Error: este modo necesita una terminal interactiva. Usa --status para consultar el estado sin modificar archivos")
		return 2
	}
	statuses := map[string]OptionStatus{}
	for _, o := range options {
		statuses[o.Key] = inspectState(o, dataDir)
	}
	if err := runTUI(options, dataDir, clientRoot, patcherDir, statuses); err != nil {
		fmt.Fprintf(os.Stderr, "Error: %v\n", err)
		return 1
	}
	return 0
}

func main() {
	os.Exit(run(os.Args[1:]))
}
