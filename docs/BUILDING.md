# Building decks4all

Everything builds from one `Makefile`. The PortMaster, Linux, Windows and
PS Vita packages are made on Linux (Debian/Ubuntu commands shown); the macOS
app is made on a Mac.

## Quick desktop build (any Linux, for development)

    sudo apt install build-essential libsdl2-dev
    make host
    ./build/decks4all.host ~/Music          # or: OD2_LOG_STDERR=1 ./build/decks4all.host
    make test                         # offline smoke test, writes build/browser.png

## Handheld (PortMaster, aarch64)

    sudo apt install gcc-aarch64-linux-gnu binutils-aarch64-linux-gnu zip
    make port                         # -> dist/decks4all-1.0-PortMaster.zip

`cross/` holds the SDL2 headers and an aarch64 `libSDL2-2.0.so.0` to link
against; at run time the handheld's own SDL2 is used. Use your own sysroot
with `make aarch64 ARM_INC=... ARM_LIB=...`.

Install: copy the zip's contents into `roms/ports/` (or install the zip with
PortMaster). The launcher `decks4all.sh` passes the device's button
layout in as `OD2_BTN_*` variables and sets the music and data folders.

## PS Vita homebrew (VitaSDK)

Install VitaSDK and its SDL2 port (`vdpm install SDL2`) on a Linux build
machine, then build the VPK:

    export VITASDK=/usr/local/vitasdk
    make vita

The output is `build/vita/decks4all.vpk`. Copy it to the Vita and install it
with VitaShell. The default title ID is `OD2D40001`; set
`VITA_TITLEID=ABCD12345` (four letters followed by five digits) when building
if you need a different ID.

The port uses SDL2 for display, audio and controls. Music is read from
`ux0:/music` by default, and settings, mappings and analysis cache are stored
in `ux0:data/decks4all`. MIDI input is received over Wi-Fi from the bridge in
`platform/midi-bridge/`; the Vita and the bridge must be on the same local
network. The app listens on UDP port `24680` by default. The port can be
overridden at launch with `OD2_MIDI_UDP_PORT`. Test audio playback, controller
button mapping and performance on Vita hardware; desktop/PortMaster builds do
not validate those device-specific paths. The VPK includes a 128x128 indexed
PNG icon, as required by the Vita installer.

### Raspberry Pi Zero 2 W MIDI bridge

The bridge uses the Starlight as a USB-MIDI device and forwards its raw MIDI
bytes to the Vita. It does not route audio; the controller's audio interface
is not used. No Python packages are needed.

1. Connect the Pi and Vita to the same Wi-Fi network. Find the Vita's IP in
   Settings > Network > View Connection Status.
2. On Raspberry Pi OS, ensure the Starlight appears as an ALSA MIDI device:
   `ls /dev/snd/midiC*D*`. Connect it through a powered USB OTG hub if needed.
3. Copy `platform/midi-bridge/midi_bridge.py` to the Pi and run:

       python3 midi_bridge.py --target 192.168.1.50

   Replace the example address with the Vita's IP. The bridge selects the
   first `/dev/snd/midiC*D*` device; use `--device /dev/snd/midiC1D0` to choose
   one explicitly. If access is denied, add the running user to the `audio`
   group or run the bridge with `sudo`.
4. Open Settings > Button & MIDI mapping in decks4all. It should show
   `Wi-Fi MIDI :24680`. Use MIDI Learn to bind the Starlight's controls.

To test the physical Starlight from Windows, list the MIDI inputs and start
the bridge (it selects `DJControl Starlight` by default):

    python midi_bridge.py --list
    python midi_bridge.py --target <Vita-IP> --monitor

Move a control and confirm MIDI bytes appear in the terminal. For a PC/Vita
smoke test without the controller, run `python midi_bridge.py --target
<Vita-IP> --test-note` or `--test-cc`; use MIDI Learn in the Vita app to
confirm reception. Both test modes work on Windows too.

An ESP32-S3 can also serve as the standalone bridge, but it needs USB-MIDI
host firmware that is not implemented yet. See the
[ESP32-S3 bridge specification](ESP32_MIDI_BRIDGE.md) for hardware,
protocol, and validation requirements.

## Linux desktop (x86_64)

    pip install ziglang               # optional, recommended: old-glibc build
    make linux                        # -> dist/decks4all-1.0-Linux-x86_64.tar.gz

With zig available, the binary is built against glibc 2.27, so it runs on
Ubuntu 18.04 / Debian 10 / Fedora 28 and newer. Without zig it is built
with gcc for this machine's glibc. Users need their distribution's SDL2
package (2.0.18 or newer).

## Windows (x64), cross-compiled on Linux

    sudo apt install gcc-mingw-w64-x86-64 zip
    make fetch-sdl-windows            # once: SDL2 MinGW development files into cross/windows/
    make windows                      # -> dist/decks4all-1.0-Windows.zip

The result is one self-contained `.exe` (SDL2 linked statically; only
Windows' own DLLs are used). `platform/windows/decks4all.rc` adds the icon,
version info and a manifest that makes file paths UTF-8 (music files with
accents work on Windows 10 1903+) and the window DPI-aware.

Building on Windows itself works too with MSYS2 (MinGW-w64 UCRT64):
`pacman -S mingw-w64-ucrt-x86_64-gcc mingw-w64-ucrt-x86_64-SDL2 make`, then
use the `windows` target with `WIN_SDL=/ucrt64 CC_WIN=gcc WINDRES=windres
STRIP_WIN=strip`.

## macOS (on a Mac, Apple Silicon or Intel)

    bash ./platform/macos/build_macos.sh   # or double-click "Build on Mac.command"

Needs the Xcode Command Line Tools (the script offers to install them) and
Homebrew for SDL2. SDL2 is linked statically, so the app runs on other Macs
of the same processor type with nothing installed. Output:
`build/mac/decks4all.app` and a zip next to it.

The app is ad-hoc signed, not notarized: on another Mac, right-click >
Open the first time. If the CoreMIDI part fails to compile on an unusual
SDK, the script rebuilds without MIDI and says so.

## Everything at once

    make dist                         # port + linux + windows + source into dist/

## Source archives and the Mac kit

    make source                       # -> dist/decks4all-1.0-source.zip / .tar.gz
                                      #    dist/decks4all-1.0-macOS.zip (the same, as a Mac build kit)

Package names: `decks4all-<version>-<platform>`. The PortMaster zip keeps
`"name": "decks4all.zip"` in `port.json` (PortMaster's id for the port).

## Changing the fonts

The fonts are embedded in `src/fonts.c`, generated from `assets/` with
`tools/embed.py`.
