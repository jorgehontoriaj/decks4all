# decks4all para PS Vita

[![PS Vita build & release](https://github.com/jorgehontoriaj/decks4all/actions/workflows/vita-release.yml/badge.svg)](https://github.com/jorgehontoriaj/decks4all/actions/workflows/vita-release.yml)
[![Licencia: GPL-3.0](https://img.shields.io/badge/licencia-GPL--3.0-blue.svg)](LICENSE)
[![Base: decks4all 1.5.7](https://img.shields.io/badge/base-decks4all%201.5.7-orange.svg)](https://github.com/kimschultzdev/decks4all)

Port a la **PS Vita** de **decks4all**, un reproductor DJ de una o dos cubiertas escrito en C11 sobre SDL2. Corre como
homebrew nativo (no es un emulador): análisis de BPM, rejilla de compases, sincronía, bucles, hotcues, efectos, EQ,
stems y navegador de biblioteca, controlados con los botones de la consola, el panel táctil trasero o un controlador MIDI
por Wi-Fi.

> **English summary.** decks4all runs natively on a PS Vita (homebrew, HENkaku/Ensō): two decks with BPM analysis,
> beat grids, sync, loops, hot cues, FX, EQ and stems. The rear touchpad acts as L2/R2/L3/R3, and a USB-MIDI controller
> can drive it through a small UDP bridge over Wi-Fi. This fork tracks upstream
> [kimschultzdev/decks4all](https://github.com/kimschultzdev/decks4all) (currently 1.5.7) and adds the Vita platform layer.
> Ported to the PS Vita by one of the creators of [DjMirror](https://djmirror.com).

Portado a la PS Vita por uno de los creadores de [DjMirror](https://djmirror.com).

![decks4all con dos canciones en reproducción, a la resolución de la Vita (960×544)](docs/images/decks4all-vita-960x544.png)

*Dos pistas cargadas y sonando (128 y 125 BPM, ambas en 8A). No es una captura de la consola: es la interfaz del programa renderizada en un PC (Ubuntu/WSL) a 960×544, la resolución de la Vita, con pistas sintéticas. En la consola, la ayuda del pie muestra O, X, △ y □ en lugar de las letras del teclado.*

## Qué incluye

| Área | Detalle |
| --- | --- |
| Cubiertas | Dos cubiertas con MP3, FLAC, WAV, AIFF y M4A (AAC y Apple Lossless) |
| Análisis | BPM de 60 a 260, rejilla de compases, cue automático, tonalidad (Camelot) y volumen; el resultado se guarda en caché |
| Sincronía | SYNC con bucle de fase, key lock con WSOLA, cue, bucles y saltos cuantizados |
| Mezcla | EQ aislador de 3 bandas, FX de stick (filtros, eco, roll, reverb, gate, crush, flanger, ruido), crossfader con 5 curvas |
| Hotcues | 8 por cubierta |
| Stems | Pistas separadas en ordenador (voz, batería, bajo, otros) |
| Biblioteca | Navegador de carpetas con orden por nombre, artista, BPM, tonalidad o duración |
| Mapeo | Tres capas de botones y MIDI learn |

Todas las funciones y su detalle: [docs/UPSTREAM_README.md](docs/UPSTREAM_README.md).

## Lo propio de la Vita

| Función | Cómo funciona |
| --- | --- |
| **Botones** | O, X, △ y □ se corresponden con A, B, X e Y del programa; las capas se activan manteniendo SELECT o START |
| **Panel táctil trasero** | Los cuatro cuadrantes hacen de **L2 / R2 / L3 / R3** |
| **MIDI por Wi-Fi** | Un *bridge* reenvía un controlador USB-MIDI por UDP al puerto 24680 de la Vita ([guía](docs/BUILDING.md), [ESP32](docs/ESP32_MIDI_BRIDGE.md)) |
| **Rendimiento** | CPU a 444 MHz, GPU a 222 MHz |
| **Datos y log** | `ux0:data/decks4all/`, con `log.txt` |

## Instalación rápida

1. Necesitas una Vita con HENkaku o Ensō y VitaShell.
2. Descarga `decks4all-<versión>-Vita.vpk` de [Releases](../../releases) e instálalo con VitaShell.
3. Copia tu música a la Vita y abre **decks4all**.
4. Para un controlador MIDI, ejecuta el bridge en un PC o una Raspberry Pi en la misma red:

```sh
python platform/midi-bridge/midi_bridge.py --target <IP-de-la-Vita> --monitor
```

Cada release incluye `SHA256SUMS` para comprobar el archivo.

## Compilar

En Linux (Debian/Ubuntu) con [VitaSDK](https://vitasdk.org) y su SDL2:

```sh
export VITASDK=/usr/local/vitasdk
vdpm sdl2                  # SDL2 para Vita (una vez)
make vita                  # -> build/vita/decks4all.vpk
```

El resto de plataformas (PortMaster, Windows, macOS, Linux) se compilan como en el proyecto original; ver
[docs/BUILDING.md](docs/BUILDING.md).

## Releases automáticas

El flujo [`vita-release.yml`](.github/workflows/vita-release.yml) compila el VPK en cada push y pull request. Al subir un tag
se publica una release con el `.vpk`, el código fuente y `SHA256SUMS`; las notas salen de `docs/releases/<tag>.md`:

```sh
git tag v1.5.7 && git push fork v1.5.7
```

## Documentación

| Documento | Contenido |
| --- | --- |
| [docs/VITA_PORT.html](docs/VITA_PORT.html) | Resumen gráfico del port: controles, MIDI y estado |
| [docs/BUILDING.md](docs/BUILDING.md) | Compilación en todas las plataformas y releases automáticas |
| [docs/ESP32_MIDI_BRIDGE.md](docs/ESP32_MIDI_BRIDGE.md) | Bridge MIDI con un ESP32 |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Cómo está hecho el programa y la capa de plataforma |
| [docs/UPSTREAM_README.md](docs/UPSTREAM_README.md) | README del proyecto original, con todas las funciones |
| [docs/CHANGELOG.md](docs/CHANGELOG.md) | Cambios por versión |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Cómo colaborar |

## Estructura del repositorio

```
src/              el programa: motor de audio, interfaz, biblioteca, mapeo, capa de plataforma (plat.c)
platform/vita/    CMake, icono y datos de la Vita
platform/midi-bridge/   bridge USB-MIDI a UDP para la Vita
platform/         el resto de plataformas (Android, iOS, Windows, macOS, Linux)
third_party/      librerías incluidas (faad2, ALAC, xwax, yxml, stb, dr_libs)
docs/             documentación
.github/workflows/  compilación y releases automáticas
```

## Estado

Fusionado con decks4all **1.5.7**. La integración con la Vita compila y enlaza en CI; falta comprobar en una consola real
el comportamiento del panel táctil trasero, el MIDI por Wi-Fi y las funciones de red de la versión 1.5.7.
Si encuentras un fallo, adjunta `ux0:data/decks4all/log.txt` en un [issue](../../issues).

## Créditos y licencias

- **decks4all** es obra de [kimschultzdev](https://github.com/kimschultzdev/decks4all); este repositorio es un fork con la capa de PS Vita.
- Port a la PS Vita por uno de los creadores de [DjMirror](https://djmirror.com).
- Licencia **GPL-3.0** ([LICENSE](LICENSE)). Las librerías de terceros conservan las suyas: ver [THIRD_PARTY.md](THIRD_PARTY.md).
