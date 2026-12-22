package main

import (
	"errors"
	"os"
	"path/filepath"
	"testing"
	"time"
)

func makeFixture(t *testing.T) (root, patcherDir, dataDir string) {
	t.Helper()
	root = t.TempDir()
	patcherDir = filepath.Join(root, "client_patcher")
	dataDir = filepath.Join(root, "Data")
	if err := os.MkdirAll(dataDir, 0755); err != nil {
		t.Fatal(err)
	}
	write := func(rel string, data []byte) {
		path := filepath.Join(root, rel)
		if err := os.MkdirAll(filepath.Dir(path), 0755); err != nil {
			t.Fatal(err)
		}
		if err := os.WriteFile(path, data, 0644); err != nil {
			t.Fatal(err)
		}
	}
	for _, key := range optionOrder {
		switch key {
		case "character_creatures":
			write("client_patcher/character_creatures/on/patch-A.mpq", []byte("onA"))
			write("client_patcher/character_creatures/on/patch-C.mpq", []byte("creatures-C"))
			write("client_patcher/character_creatures/on/patch-Z.mpq", []byte("hdZ"))
			write("client_patcher/character_creatures/off/patch-A.mpq", []byte("offA"))
			write("client_patcher/character_creatures/off/patch-Z.mpq", []byte("sdZ"))
		case "equipment":
			write("client_patcher/equipment/on/patch-G.mpq", []byte("equipment-G"))
		case "interface":
			write("client_patcher/interface/on/patch-I.mpq", []byte("interface-I"))
		case "sounds":
			write("client_patcher/sounds/on/patch-S.mpq", []byte("sounds-S"))
		case "spell_particle":
			write("client_patcher/spell_particle/on/patch-P.mpq", []byte("spell-P"))
		case "world":
			write("client_patcher/world/on/patch-B.mpq", []byte("world-B"))
			write("client_patcher/world/on/patch-D.mpq", []byte("world-D"))
			write("client_patcher/world/on/patch-E.mpq", []byte("world-E"))
		}
	}
	configureCache(patcherDir)
	return root, patcherDir, dataDir
}

func TestApplyAndStateTransitions(t *testing.T) {
	_, patcherDir, dataDir := makeFixture(t)
	options, err := loadOptions(patcherDir)
	if err != nil {
		t.Fatal(err)
	}
	on := map[string]bool{}
	for _, o := range options {
		on[o.Key] = true
	}
	stats := applyOptions(options, on, dataDir, nil, nil)
	if len(stats.Errors) != 0 || stats.Installed != 10 || stats.Linked+stats.Copied != 10 {
		t.Fatalf("unexpected stats: %+v", stats)
	}
	for _, o := range options {
		if got := inspectState(o, dataDir).State; got != "on" {
			t.Fatalf("%s: expected on, got %s", o.Key, got)
		}
	}
	rootZ := filepath.Join(dataDir, "patch-Z.mpq")
	gotRoot, _ := os.ReadFile(rootZ)
	if string(gotRoot) != "hdZ" {
		t.Fatalf("unexpected HD root patch: %q", gotRoot)
	}
	// Corrupt one target with same-size different content -> must become mixed.
	targetC := filepath.Join(dataDir, "patch-C.mpq")
	if err := os.Remove(targetC); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(targetC, []byte("creatures-X"), 0644); err != nil {
		t.Fatal(err)
	}
	newTime := time.Now().Add(2 * time.Second)
	if err := os.Chtimes(targetC, newTime, newTime); err != nil {
		t.Fatal(err)
	}
	if got := inspectState(options[0], dataDir).State; got != "mixed" {
		t.Fatalf("expected mixed after edit, got %s", got)
	}
	stats = applyOptions(options, on, dataDir, nil, nil)
	if len(stats.Errors) != 0 || stats.Installed != 1 || inspectState(options[0], dataDir).State != "on" {
		t.Fatalf("repair failed: %+v", stats)
	}
	// Disable character_creatures -> uses off/ files and removes patch-C.
	off := map[string]bool{}
	for _, o := range options {
		off[o.Key] = true
	}
	off["character_creatures"] = false
	stats = applyOptions(options, off, dataDir, nil, nil)
	if len(stats.Errors) != 0 || inspectState(options[0], dataDir).State != "off" {
		t.Fatalf("off switch failed: %+v", stats)
	}
	gotA, _ := os.ReadFile(filepath.Join(dataDir, "patch-A.mpq"))
	if string(gotA) != "offA" {
		t.Fatalf("expected offA, got %q", gotA)
	}
	if _, err := os.Stat(targetC); !os.IsNotExist(err) {
		t.Fatalf("patch-C should be removed: %v", err)
	}
	gotRoot, _ = os.ReadFile(rootZ)
	if string(gotRoot) != "sdZ" {
		t.Fatalf("expected SD root patch, got %q", gotRoot)
	}
}

func TestSameContentMiddleChange(t *testing.T) {
	dir := t.TempDir()
	src := filepath.Join(dir, "src.bin")
	target := filepath.Join(dir, "target.bin")
	data := make([]byte, 2*1024*1024+123)
	for i := range data {
		data[i] = byte(i % 251)
	}
	if err := os.WriteFile(src, data, 0644); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(target, data, 0644); err != nil {
		t.Fatal(err)
	}
	pf := PatchFile{Name: "src.bin", Source: src, Size: int64(len(data))}
	if !sameContent(target, pf) {
		t.Fatal("identical files should match")
	}
	changed := append([]byte{}, data...)
	changed[len(changed)/2] ^= 0xFF
	if err := os.WriteFile(target, changed, 0644); err != nil {
		t.Fatal(err)
	}
	// Ensure the edit has a different mtime than the cached signature key.
	newTime := time.Now().Add(2 * time.Second)
	if err := os.Chtimes(target, newTime, newTime); err != nil {
		t.Fatal(err)
	}
	if sameContent(target, pf) {
		t.Fatal("same-size middle change must not match")
	}
}

func TestCopyFallback(t *testing.T) {
	dir := t.TempDir()
	configureCache(dir)
	src := filepath.Join(dir, "src.bin")
	dst := filepath.Join(dir, "dst.bin")
	data := make([]byte, 1024*1024+17)
	for i := range data {
		data[i] = byte(i % 253)
	}
	if err := os.WriteFile(src, data, 0644); err != nil {
		t.Fatal(err)
	}
	oldLink := linkFile
	linkFile = func(string, string) error { return errors.New("hardlinks disabled") }
	defer func() { linkFile = oldLink }()
	var lastDone, lastTotal int64
	how, err := installFile(src, dst, func(done, total int64) {
		lastDone, lastTotal = done, total
	})
	if err != nil {
		t.Fatal(err)
	}
	if how != "copied" || lastDone != int64(len(data)) || lastTotal != int64(len(data)) {
		t.Fatalf("unexpected copy result: how=%s done=%d total=%d", how, lastDone, lastTotal)
	}
	got, err := os.ReadFile(dst)
	if err != nil {
		t.Fatal(err)
	}
	if string(got) != string(data) {
		t.Fatal("copied content differs")
	}
	if !sameContent(dst, PatchFile{Name: "src.bin", Source: src, Size: int64(len(data))}) {
		t.Fatal("copied file should match source")
	}
	saveCache()
}

func TestWrapText(t *testing.T) {
	lines := wrapText("abcdefghij", 4)
	if len(lines) != 3 || lines[0] != "abcd" || lines[2] != "ij" {
		t.Fatalf("unexpected wrap: %#v", lines)
	}
}

func TestStatusHelpers(t *testing.T) {
	if formatSize(1024) != "1.0 KB" {
		t.Fatalf("formatSize unexpected: %s", formatSize(1024))
	}
	if stateLabel("mixed") != "MIXTO" {
		t.Fatal("stateLabel mixed")
	}
	if statusMatchesDesired(OptionStatus{"off"}, true) {
		t.Fatal("off must not match desired on")
	}
	if !statusMatchesDesired(OptionStatus{"off"}, false) {
		t.Fatal("off must match desired off")
	}
}
