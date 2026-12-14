# ESP32-S3 USB-MIDI bridge for PS Vita

## Status

This is an implementation specification, not a released firmware project.
The Vita UDP receiver and the Windows/Linux bridge are in the repository;
ESP32-S3 firmware has not been written or tested with the DJControl Starlight.
Do not treat the hardware checklist below as a tested bill of materials.

The Windows bridge has received real MIDI messages from a DJControl Starlight
and successfully sent them to the Vita. Raspberry Pi Zero 2 W support is
implemented in the same Python bridge through ALSA, but has not yet been
validated on a physical Pi.

## What the bridge does

The ESP32-S3 would replace the Windows PC or Raspberry Pi during use:

1. The DJControl Starlight is connected to the ESP32-S3 USB host port.
2. The ESP32 reads the controller's USB-MIDI input. It does not need to use
   the controller's audio interface.
3. The firmware converts USB-MIDI event packets to ordinary MIDI bytes and
   sends them over Wi-Fi as UDP datagrams.
4. decks4all on the Vita receives those bytes and applies the MIDI mapping.

The Vita and ESP32-S3 must be connected to the same local Wi-Fi network. The
PC is still needed to build and flash firmware during development, but not
while playing.

The Vita USB cable used by VitaShell is not part of this signal path. It is
only for file transfer; MIDI is sent over Wi-Fi.

## Hardware requirements

- An ESP32-S3 development board with its USB OTG pins exposed on a connector
  that supports **USB host mode**. A connector used only for USB-to-serial
  programming is not sufficient. Check the exact board schematic and manual.
- USB host VBUS at 5 V with enough current for the Starlight. A powered USB
  hub is recommended if the board cannot reliably provide the controller's
  current demand. Do not power the controller from a 3.3 V GPIO.
- A USB data cable from the Starlight to the host port or powered hub.
- A 2.4 GHz Wi-Fi access point that both the Vita and ESP32-S3 can join.
- A way to view the ESP32 serial log while developing and diagnosing.

USB host power wiring is board-specific. Follow the board's documented host
power circuit; avoid connecting two independent 5 V supplies in a way that
back-feeds either supply. There is no universal ESP32-S3 pinout for host
power or USB data, so board-specific wiring can only be documented after
choosing the exact development board.

Espressif documents a USB Host stack for ESP32-S3 with Full-Speed and
Low-Speed support and an API intended to be used by host class drivers or a
custom driver: [ESP-IDF USB Host documentation](https://docs.espressif.com/projects/esp-usb/en/latest/esp32s3/usb_host.html).
The USB-MIDI class handling still needs to be selected or implemented for
the chosen firmware stack.

## Firmware requirements

Use ESP-IDF and pin a stable ESP-IDF/USB component version in the firmware
project. The firmware needs the following parts:

1. **Network setup**
   - Join the 2.4 GHz Wi-Fi network as a station.
   - Configure the Vita's IPv4 address and UDP port.
   - Report Wi-Fi connection and UDP send errors on the serial console.
   - Keep Wi-Fi credentials out of committed source files; configure them
     locally or through a setup mechanism.

2. **USB host and MIDI interface**
   - Start the USB Host library and handle device arrival/removal.
   - Enumerate the Starlight and inspect its descriptors. Select and claim
     the MIDI Streaming input interface and its IN endpoint; ignore unrelated
     audio interfaces.
   - Log the detected VID/PID, selected interface and endpoint, and report
     unsupported descriptors instead of silently appearing connected.
   - Resume reading after disconnect/reconnect without requiring a reboot.

3. **USB-MIDI conversion**
   - USB-MIDI 1.0 uses four-byte event packets: a cable/CIN header followed
     by up to three MIDI bytes. Do not forward the USB header or unused
     padding bytes to the Vita.
   - Decode the packet's CIN/message length and preserve the MIDI byte order.
     The application currently uses Note On/Off and Control Change for
     mappings; forwarding complete valid MIDI messages is preferred.
   - Keep USB event handling bounded and avoid blocking on Wi-Fi sends. A
     small queue between USB callbacks and the network sender is appropriate.

4. **UDP forwarding**
   - Send raw MIDI bytes as the UDP payload, with no custom header, JSON,
     USB-MIDI event header, or RTP-MIDI framing.
   - Prefer one complete MIDI message per datagram. For example:
     - `B0 07 40` — Control Change, channel 1, controller 7, value 64.
     - `90 3C 7F` — Note On, channel 1, note 60, velocity 127.
   - UDP has no delivery acknowledgement or retransmission. Keep packets
     short and send them promptly; do not batch unrelated controls into
     large datagrams.

## Vita and network configuration

1. Connect the Vita to the Wi-Fi network and find its address in
   **Settings > Network > View Connection Status**.
2. Start decks4all and open **Settings > Button & MIDI mapping**. The device
   label should read `Wi-Fi MIDI :24680`.
3. Configure the ESP32-S3 firmware to send to the Vita's address on UDP port
   `24680`. If `OD2_MIDI_UDP_PORT` is used to change the Vita port, configure
   the same port in the bridge.
4. Use a DHCP reservation for the Vita or update the ESP32 target address
   whenever the Vita receives a different address.
5. Keep both devices on a trusted local network. The current UDP receiver
   does not provide pairing, encryption, or sender authentication.

The receiver's default port is defined in `src/plat.c`. Its MIDI device label
and first-packet notification provide useful diagnostics: the label confirms
the listener opened; `Wi-Fi MIDI: input received` confirms a UDP datagram
arrived, not that its payload was a valid MIDI message.

## Development and acceptance tests

Perform these checks in order:

1. **Network-only test:** before implementing USB MIDI, have the firmware send
   a synthetic CC message or CC sweep to the Vita. Confirm the first-packet
   notification appears.
2. **USB enumeration:** connect the Starlight to the ESP32-S3 host port.
   Confirm the serial log shows the device and a usable MIDI input endpoint.
3. **MIDI decoding:** move a fader and press buttons. Confirm the serial log
   shows complete raw messages such as `B0 ... ...`; verify the USB event
   header and padding are not included.
4. **End-to-end mapping:** use the Vita's physical Triangle button to enter
   MIDI Learn, bind a control, then move or press that Starlight control.
   Confirm the selected decks4all action responds.
5. **Reliability:** test a continuous fader sweep, repeated button presses,
   controller disconnect/reconnect, and a temporary Wi-Fi interruption.
   The bridge should recover and report failures without restarting the Vita.
6. **No-audio scope:** confirm this bridge only carries controls. It does not
   send the Starlight's audio to the Vita or replace the Vita's audio output.

If the ESP32 reports MIDI bytes but the Vita shows no first-packet notice,
check the Vita IP, UDP port, and shared Wi-Fi network. If the Vita shows the
notice but MIDI Learn does not react, inspect the raw bytes and confirm they
are valid Note or CC messages.

## Current alternative: Raspberry Pi Zero 2 W

For an existing implementation that needs less firmware development, use
`platform/midi-bridge/midi_bridge.py` on a Raspberry Pi OS system.
It reads ALSA raw-MIDI and forwards the bytes to the Vita. The setup and
commands are in [Building decks4all](BUILDING.md#raspberry-pi-zero-2-w-midi-bridge).
Use a USB OTG host connection and provide adequate power to the Starlight.

The ESP32-S3 is a smaller embedded alternative, but it is not currently a
plug-and-play option: the USB-MIDI host handling and firmware described here
must be implemented and tested first.
