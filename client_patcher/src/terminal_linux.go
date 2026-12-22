//go:build linux

package main

import (
	"errors"
	"os"
	"os/signal"
	"sync"
	"syscall"
	"unsafe"
)

const (
	ioctlTCGETS     = 0x5401
	ioctlTCSETS     = 0x5402
	ioctlTIOCGWINSZ = 0x5413

	lflagISIG   = 0x0001
	lflagICANON = 0x0002
	lflagECHO   = 0x0008
	lflagIEXTEN = 0x8000
	ccVTIME     = 5
	ccVMIN      = 6
)

type winsize struct {
	Row    uint16
	Col    uint16
	Xpixel uint16
	Ypixel uint16
}

func ioctl(fd uintptr, request uintptr, arg unsafe.Pointer) syscall.Errno {
	_, _, errno := syscall.Syscall(syscall.SYS_IOCTL, fd, request, uintptr(arg))
	return errno
}

func terminalIsTerminal() bool {
	var termios syscall.Termios
	return ioctl(1, ioctlTCGETS, unsafe.Pointer(&termios)) == 0
}

func setupTerminal() (func(), error) {
	var old syscall.Termios
	if errno := ioctl(0, ioctlTCGETS, unsafe.Pointer(&old)); errno != 0 {
		return nil, errors.New("este modo necesita una terminal interactiva")
	}
	newState := old
	newState.Lflag &^= uint32(lflagISIG | lflagICANON | lflagECHO | lflagIEXTEN)
	newState.Cc[ccVMIN] = 1
	newState.Cc[ccVTIME] = 0
	// OPOST/ONLCR are deliberately preserved so "\n" output retracts to column 0.
	if errno := ioctl(0, ioctlTCSETS, unsafe.Pointer(&newState)); errno != 0 {
		return nil, errors.New("no se pudo configurar la terminal")
	}
	sigCh := make(chan os.Signal, 1)
	signal.Notify(sigCh, syscall.SIGTERM, syscall.SIGHUP)
	var once sync.Once
	restoreRaw := func() {
		once.Do(func() {
			_ = ioctl(0, ioctlTCSETS, unsafe.Pointer(&old))
		})
	}
	restore := func() {
		signal.Stop(sigCh)
		restoreRaw()
	}
	go func() {
		sig := <-sigCh
		restoreRaw()
		code := 1
		if s, ok := sig.(syscall.Signal); ok {
			code = 128 + int(s)
		}
		os.Exit(code)
	}()
	return restore, nil
}

func terminalSize() (int, int) {
	var ws winsize
	if errno := ioctl(1, ioctlTIOCGWINSZ, unsafe.Pointer(&ws)); errno == 0 {
		if ws.Col > 0 && ws.Row > 0 {
			return int(ws.Col), int(ws.Row)
		}
	}
	return 100, 30
}

func readByteBlocking() (byte, error) {
	var b [1]byte
	for {
		n, err := syscall.Read(0, b[:])
		if err == syscall.EINTR {
			continue
		}
		if err != nil {
			return 0, err
		}
		if n == 0 {
			return 0, errors.New("entrada cerrada")
		}
		return b[0], nil
	}
}

func waitReadable(timeoutMs int64) bool {
	tv := syscall.Timeval{Sec: timeoutMs / 1000, Usec: (timeoutMs % 1000) * 1000}
	var remaining *syscall.Timeval = &tv
	for {
		var fds syscall.FdSet
		fds.Bits[0] = 1 // stdin fd 0
		cur := *remaining
		n, err := syscall.Select(1, &fds, nil, nil, &cur)
		if err == syscall.EINTR {
			// Reinitialize the fd set and timeout before retrying.
			remaining = &tv
			continue
		}
		return err == nil && n > 0
	}
}

func readKey() (string, error) {
	first, err := readByteBlocking()
	if err != nil {
		if errors.Is(err, syscall.EBADF) {
			return "quit", nil
		}
		return "", err
	}
	if first == 0x1b {
		if !waitReadable(30) {
			return "escape", nil
		}
		second, err := readByteBlocking()
		if err != nil {
			return "", err
		}
		if second == '[' {
			// CSI sequence: consume up to and including its final byte.
			firstFinal := true
			for i := 0; i < 32; i++ {
				if !waitReadable(30) {
					return "", nil
				}
				b, err := readByteBlocking()
				if err != nil {
					return "", err
				}
				if b >= 0x40 && b <= 0x7e {
					if firstFinal {
						switch b {
						case 'A':
							return "up", nil
						case 'B':
							return "down", nil
						case 'C':
							return "right", nil
						case 'D':
							return "left", nil
						}
					}
					return "", nil
				}
				firstFinal = false
			}
			return "", nil
		}
		if second == 'O' {
			if !waitReadable(30) {
				return "escape", nil
			}
			third, err := readByteBlocking()
			if err != nil {
				return "", err
			}
			switch third {
			case 'A':
				return "up", nil
			case 'B':
				return "down", nil
			case 'C':
				return "right", nil
			case 'D':
				return "left", nil
			}
			return "", nil
		}
		// Alt+key or an unknown ESC prefix: consume it without leaking bytes.
		return "escape", nil
	}
	switch first {
	case 0x03:
		return "quit", nil
	case '\r':
		return "enter", nil
	case '\n':
		return "enter", nil
	case ' ':
		return " ", nil
	}
	return string(rune(first)), nil
}
