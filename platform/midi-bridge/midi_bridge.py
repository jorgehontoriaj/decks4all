#!/usr/bin/env python3
"""Forward USB-MIDI input to decks4all over UDP."""

import argparse
import ctypes
import glob
import os
import select
import socket
import sys
import time

DEFAULT_PORT = 24680


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", help="PS Vita IP address")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="UDP port (default: %(default)s)")
    parser.add_argument("--device", help="ALSA device path on Linux or name substring on Windows")
    parser.add_argument("--list", action="store_true", help="list available MIDI input devices and exit")
    parser.add_argument("--monitor", action="store_true", help="print MIDI messages while forwarding")
    tests = parser.add_mutually_exclusive_group()
    tests.add_argument("--test-note", action="store_true", help="send a synthetic note-on/off and exit")
    tests.add_argument("--test-cc", action="store_true", help="send a synthetic CC sweep and exit")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    if not args.list and not args.target:
        parser.error("--target is required unless --list is used")
    return args


def windows_midi_devices():
    from ctypes import wintypes

    class MidiInCaps(ctypes.Structure):
        _fields_ = [
            ("manufacturer_id", wintypes.WORD),
            ("product_id", wintypes.WORD),
            ("driver_version", wintypes.DWORD),
            ("product_name", wintypes.WCHAR * 32),
            ("support", wintypes.DWORD),
        ]

    winmm = ctypes.WinDLL("winmm")
    winmm.midiInGetNumDevs.restype = wintypes.UINT
    winmm.midiInGetDevCapsW.argtypes = [
        ctypes.c_size_t,
        ctypes.POINTER(MidiInCaps),
        wintypes.UINT,
    ]
    winmm.midiInGetDevCapsW.restype = wintypes.UINT

    devices = []
    for device_id in range(winmm.midiInGetNumDevs()):
        caps = MidiInCaps()
        result = winmm.midiInGetDevCapsW(device_id, ctypes.byref(caps), ctypes.sizeof(caps))
        if result == 0:
            devices.append((device_id, caps.product_name))
    return winmm, devices


def list_devices():
    if sys.platform == "win32":
        _, devices = windows_midi_devices()
        for device_id, name in devices:
            print("{}: {}".format(device_id, name))
    elif sys.platform == "linux":
        devices = sorted(glob.glob("/dev/snd/midiC*D*"))
        print("\n".join(devices) if devices else "No ALSA raw-MIDI devices found.")
    else:
        raise SystemExit("Device listing is supported on Windows and Linux.")


def forward_windows(sock, target, device_filter, monitor):
    from ctypes import wintypes

    winmm, devices = windows_midi_devices()
    needle = (device_filter or "DJControl Starlight").casefold()
    selected = next(((device_id, name) for device_id, name in devices if needle in name.casefold()), None)
    if not selected:
        names = ", ".join(name for _, name in devices) or "none"
        raise SystemExit("No MIDI input matching {!r}. Available inputs: {}".format(needle, names))

    device_id, name = selected
    callback_type = ctypes.WINFUNCTYPE(
        None, ctypes.c_size_t, wintypes.UINT, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_size_t
    )

    def on_midi(_handle, message, _instance, packed, _timestamp):
        if message not in (0x3C3, 0x3CC):  # MIM_DATA, MIM_MOREDATA
            return
        status = int(packed) & 0xFF
        if status < 0x80:
            return
        if status >= 0xF8:
            size = 1
        elif status >= 0xF0:
            size = {0xF1: 2, 0xF2: 3, 0xF3: 2, 0xF6: 1}.get(status, 0)
        else:
            size = 2 if status & 0xE0 == 0xC0 else 3
        if not size:
            return
        data = bytes((int(packed) >> (8 * i)) & 0xFF for i in range(size))
        try:
            sock.sendto(data, target)
            if monitor:
                print("MIDI:", data.hex(" "), flush=True)
        except OSError as exc:
            print("UDP send failed: {}".format(exc), file=sys.stderr, flush=True)

    callback = callback_type(on_midi)
    handle = ctypes.c_size_t()
    winmm.midiInOpen.argtypes = [
        ctypes.POINTER(ctypes.c_size_t), wintypes.UINT, callback_type, ctypes.c_size_t, wintypes.DWORD
    ]
    winmm.midiInOpen.restype = wintypes.UINT
    result = winmm.midiInOpen(ctypes.byref(handle), device_id, callback, 0, 0x00030000)
    if result:
        raise SystemExit("Could not open {} (WinMM error {}).".format(name, result))

    winmm.midiInStart.argtypes = [ctypes.c_size_t]
    winmm.midiInStart.restype = wintypes.UINT
    result = winmm.midiInStart(handle.value)
    if result:
        winmm.midiInClose(handle.value)
        raise SystemExit("Could not start {} (WinMM error {}).".format(name, result))

    print('Forwarding Windows MIDI input "{}" to {}:{} (Ctrl+C to stop)'.format(name, *target))
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        return 0
    finally:
        winmm.midiInStop(handle.value)
        winmm.midiInReset(handle.value)
        winmm.midiInClose(handle.value)


def send_test(sock, target, cc=False):
    packets = (
        (bytes((0xB0, 1, 0)), bytes((0xB0, 1, 127)), bytes((0xB0, 1, 0)))
        if cc else
        (bytes((0x90, 60, 100)), bytes((0x80, 60, 0)))
    )
    for packet in packets:
        sock.sendto(packet, target)
        time.sleep(0.1)
    print("Sent synthetic MIDI test messages to {}:{}".format(*target))


def main():
    args = parse_args()
    if args.list:
        list_devices()
        return 0
    target = (args.target, args.port)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        if args.test_note or args.test_cc:
            send_test(sock, target, args.test_cc)
            return 0

        if sys.platform == "win32":
            return forward_windows(sock, target, args.device, args.monitor)
        if sys.platform != "linux":
            raise SystemExit("USB-MIDI capture requires Windows or Linux; use --test-note/--test-cc for a synthetic test.")
        devices = sorted(glob.glob("/dev/snd/midiC*D*"))
        device = args.device or (devices[0] if devices else None)
        if not device:
            raise SystemExit("No ALSA raw-MIDI device found in /dev/snd; connect the Starlight and retry.")

        try:
            midi_fd = os.open(device, os.O_RDONLY | os.O_NONBLOCK)
        except OSError as exc:
            raise SystemExit("Cannot open {}: {}".format(device, exc)) from exc

        print("Forwarding {} to {}:{} (Ctrl+C to stop)".format(device, *target))
        try:
            while True:
                readable, _, _ = select.select([midi_fd], [], [], 1.0)
                if not readable:
                    continue
                try:
                    data = os.read(midi_fd, 512)
                except BlockingIOError:
                    continue
                if not data:
                    raise SystemExit("MIDI device returned EOF; check the USB connection.")
                sock.sendto(data, target)
                if args.monitor:
                    print("MIDI:", data.hex(" "), flush=True)
        except KeyboardInterrupt:
            return 0
        finally:
            os.close(midi_fd)


if __name__ == "__main__":
    raise SystemExit(main())
