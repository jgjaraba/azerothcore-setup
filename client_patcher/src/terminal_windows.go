//go:build windows

package main

import (
	"errors"
	"fmt"
	"syscall"
	"unsafe"
)

const (
	stdInputHandle  = uintptr(0xFFFFFFF6) // -10
	stdOutputHandle = uintptr(0xFFFFFFF5) // -11

	enableProcessedInput = 0x0001
	enableLineInput      = 0x0002
	enableEchoInput      = 0x0004
	enableQuickEditMode  = 0x0040
	enableExtendedFlags  = 0x0080
	enableVTProcessing   = 0x0004
)

var (
	kernel32                 = syscall.NewLazyDLL("kernel32.dll")
	procGetStdHandle         = kernel32.NewProc("GetStdHandle")
	procGetConsoleMode       = kernel32.NewProc("GetConsoleMode")
	procSetConsoleMode       = kernel32.NewProc("SetConsoleMode")
	procGetConsoleScreenInfo = kernel32.NewProc("GetConsoleScreenBufferInfo")
	procReadConsoleInputW    = kernel32.NewProc("ReadConsoleInputW")
)

type coord struct {
	X int16
	Y int16
}

type smallRect struct {
	Left   int16
	Top    int16
	Right  int16
	Bottom int16
}

type consoleScreenBufferInfo struct {
	Size              coord
	CursorPosition    coord
	Attributes        uint16
	Window            smallRect
	MaximumWindowSize coord
}

type keyEventRecord struct {
	KeyDown         int32
	RepeatCount     uint16
	VirtualKeyCode  uint16
	VirtualScanCode uint16
	UnicodeChar     uint16
	ControlKeyState uint32
}

type inputRecord struct {
	EventType uint16
	_         uint16
	Event     keyEventRecord
}

func getStdHandle(handle uintptr) uintptr {
	h, _, _ := procGetStdHandle.Call(handle)
	return h
}

func terminalIsTerminal() bool {
	h := getStdHandle(stdOutputHandle)
	if h == 0 || h == ^uintptr(0) {
		return false
	}
	var mode uint32
	r, _, _ := procGetConsoleMode.Call(h, uintptr(unsafe.Pointer(&mode)))
	return r != 0
}

func setupTerminal() (func(), error) {
	out := getStdHandle(stdOutputHandle)
	if out == 0 || out == ^uintptr(0) {
		return nil, errors.New("no se pudo obtener la salida de consola")
	}
	var outMode uint32
	if r, _, _ := procGetConsoleMode.Call(out, uintptr(unsafe.Pointer(&outMode))); r == 0 {
		return nil, errors.New("este modo necesita una terminal interactiva")
	}
	if r, _, _ := procSetConsoleMode.Call(out, uintptr(outMode|enableVTProcessing)); r == 0 {
		return nil, errors.New("la consola no soporta secuencias ANSI/VT necesarias para la TUI")
	}

	in := getStdHandle(stdInputHandle)
	if in == 0 || in == ^uintptr(0) {
		_, _, _ = procSetConsoleMode.Call(out, uintptr(outMode))
		return nil, errors.New("no se pudo obtener la entrada de consola")
	}
	var inMode uint32
	if r, _, _ := procGetConsoleMode.Call(in, uintptr(unsafe.Pointer(&inMode))); r == 0 {
		_, _, _ = procSetConsoleMode.Call(out, uintptr(outMode))
		return nil, errors.New("este modo necesita una terminal interactiva")
	}
	newInMode := (inMode &^ uint32(enableProcessedInput|enableLineInput|enableEchoInput|enableQuickEditMode)) | enableExtendedFlags
	if r, _, _ := procSetConsoleMode.Call(in, uintptr(newInMode)); r == 0 {
		_, _, _ = procSetConsoleMode.Call(out, uintptr(outMode))
		return nil, errors.New("no se pudo configurar la entrada de consola")
	}
	restore := func() {
		_, _, _ = procSetConsoleMode.Call(in, uintptr(inMode))
		_, _, _ = procSetConsoleMode.Call(out, uintptr(outMode))
	}
	return restore, nil
}

func terminalSize() (int, int) {
	h := getStdHandle(stdOutputHandle)
	if h == 0 || h == ^uintptr(0) {
		return 100, 30
	}
	var info consoleScreenBufferInfo
	r, _, _ := procGetConsoleScreenInfo.Call(h, uintptr(unsafe.Pointer(&info)))
	if r == 0 {
		return 100, 30
	}
	width := int(info.Window.Right-info.Window.Left) + 1
	height := int(info.Window.Bottom-info.Window.Top) + 1
	if width <= 0 || height <= 0 {
		return 100, 30
	}
	return width, height
}

func readKey() (string, error) {
	in := getStdHandle(stdInputHandle)
	if in == 0 || in == ^uintptr(0) {
		return "", errors.New("no se pudo leer la entrada de consola")
	}
	if unsafe.Sizeof(inputRecord{}) != 20 {
		return "", fmt.Errorf("tamano inesperado de INPUT_RECORD: %d", unsafe.Sizeof(inputRecord{}))
	}
	for {
		var rec inputRecord
		var read uint32
		r, _, err := procReadConsoleInputW.Call(
			in,
			uintptr(unsafe.Pointer(&rec)),
			1,
			uintptr(unsafe.Pointer(&read)),
		)
		if r == 0 {
			return "", fmt.Errorf("ReadConsoleInputW: %v", err)
		}
		if read == 0 || rec.EventType != 1 || rec.Event.KeyDown == 0 {
			continue
		}
		ev := rec.Event
		switch ev.VirtualKeyCode {
		case 0x26:
			return "up", nil
		case 0x28:
			return "down", nil
		case 0x25:
			return "left", nil
		case 0x27:
			return "right", nil
		case 0x0D:
			return "enter", nil
		case 0x1B:
			return "escape", nil
		}
		const ctrlPressed = 0x0004 | 0x0008
		if ev.UnicodeChar == 3 || (ev.ControlKeyState&ctrlPressed != 0 && (ev.UnicodeChar == 'c' || ev.UnicodeChar == 'C')) {
			return "quit", nil
		}
		if ev.UnicodeChar == 0 {
			continue
		}
		return string(rune(ev.UnicodeChar)), nil
	}
}
