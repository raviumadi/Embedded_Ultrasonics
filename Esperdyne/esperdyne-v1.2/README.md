# ESPERDYNE V1.2

Firmware for the ESP32-S3 Esperdyne bat listener/recorder, WM8782 stereo ADC, PCM5102 DAC and 128×32 SSD1306 OLED. V1.2 keeps the normal field instrument and adds selectable USB Audio Class 2.0 operation. Author: Ravi Umadi. Test results and supported configurations are documented in [VALIDATION.md](VALIDATION.md).

Publication: Ravi Umadi, *ESPERDYNE: A Dual-Band Heterodyne Monitor and Ultrasound Recorder for Bioacoustic Field Surveys*, DOI [10.1111/2041-210x.70241](https://doi.org/10.1111/2041-210x.70241). V1.1 is the publication version, archived separately in Zenodo. V1.2 is continued development; it does not replace that publication record.

**Archived release:** [Zenodo V1.2 archive](https://doi.org/10.5281/zenodo.24649023).

[**Download the one-page operating guide (PDF)**](docs/ESPERDYNE-V1.2-Quick-Reference.pdf)

## Changes from V1.1

| Area | V1.1 | V1.2 |
|---|---|---|
| Startup | Normal instrument | Configurable normal/USB default; hold rotary switch for the other mode |
| Listening | Mixed/stereo heterodyne | MX-HT, ST-HT, MX-PT, ST-PT |
| Pass-through | None | Original audible-range monitoring without heterodyning |
| PT controls | Not applicable | Volume editing only; frequency fields hidden, tuning retained |
| USB audio | None | Mic-only, speaker-only and duplex profiles; 11 supported combinations |
| USB volume | None | Independent local playback attenuation, 5% steps, bounded 0–100% |
| Level indicators | None | Solid input edge bars; USB playback uses dotted bars |
| ADC clock | Earlier/default setup | Explicit 24.576 MHz WM8782 MCLK and checked I2S initialisation |
| SD recording | Five-second raw stereo ring buffer | Retained; original input captured before listening effects |
| Boot display | Original title | Small V1.2 label; safe USB hold/release prompt |

## Startup and normal operation

<p align="center">
  <img src="images/IMG_2344.jpeg" alt="ESPERDYNE startup screen with the V1.2 label at bottom left" width="280">
  <br>
  <em>The startup screen identifies the installed firmware as V1.2.</em>
</p>

With the source-default startup setting, release the rotary button and power on or press RESET/EN for normal mode. The SD card is required. For USB, connect the native USB connector, hold the rotary button during reset, wait for **ESPERDYNE USB / RELEASE THE KNOB**, then release it. USB starts after 50 ms of stable release; it does not initialise SD or the five-second recording buffer. A reset with the knob released returns to normal mode.

### Choose the default startup mode

Set `ESPERDYNE_DEFAULT_USB` in `EsperdyneConfig.h` before flashing:

| Value | Power on with knob released | Hold knob during power-on/reset |
|---|---|---|
| `0` (source default) | Normal standalone mode | USB mode after release |
| `1` | USB mode immediately | Normal standalone mode after release |

Holding the knob always selects the other mode. The selection is latched; release the knob at the prompt before the selected mode starts. The normal-mode prompt reads **ESPERDYNE / RELEASE THE KNOB**. A USB-default build does not require a startup press or an SD card for USB use. The USB role and format remain independent build settings. Normal mode still requires an SD card and the ADC set to 192 kHz.

The command-line helper accepts `--boot usb` or `--boot normal` (default), for example:

```sh
python3 /path/to/esperdyne-v1.2/tools/build.py --format mono192 --role duplex --boot usb
```

The one-page operating guide includes both startup choices; its numbered USB instructions describe the source-default (`0`) behaviour.

Hold the MIX button for about half a second, then release, to cycle:

**MX-HT → ST-HT → MX-PT → ST-PT → MX-HT**

HT heterodynes the two inputs; MX averages the processed channels and sends the mix to both ears, while ST preserves left/right. PT applies volume without oscillator multiplication or HT's 10× gain; it does not translate ultrasound into audible sound. In HT, press the rotary knob to switch between frequency (F) and volume (V); hold the channel-2 button while tuning to adjust that channel. PT locks editing to V and blanks the frequency fields. Returning to HT restores the edit selection and tuning.

Defaults: MX-HT, 45 kHz tuning per channel, 50% normal-mode volume. Frequency steps are 5 kHz over 10–85 kHz; volume steps are 5%. Controls act once per debounced press/hold. Settings reset on reboot. The OLED button toggles the display.

Tap RECORD to save the last five seconds of raw ADC input as stereo 16-bit PCM, 192 kHz, `REC###.WAV`. The ring buffer is 3.84 MB in PSRAM. Saving stops ADC capture, writes the ring buffer, then restarts capture; this is not continuous recording through SD writes. Listening mode does not intentionally alter the saved samples.

Normal mode has one-pixel vertical meters at the extreme edges, growing upward to 22 pixels. Left/right meters represent the raw ADC slots, independent of monitoring mode or volume. Frequency labels/values are inset three pixels. Approximate −66 to 0 dBFS peak display, fast attack, 0.8× decay per 50 ms update. Normal display refresh is independent of control changes at 20 Hz; OLED-off suppresses display transfers. These are activity indicators, not calibrated sound-pressure meters.

<p align="center">
  <img src="images/IMG_2341.jpeg" alt="Normal MX-HT screen showing independent 45 kHz tuning, frequency edit mode, volume, file index and input meters at the screen edges" width="380">
  <br>
  <em>Normal mode: independent tuning values, F/V edit selection, volume and recording file index. The bars at the left and right edges indicate microphone activity.</em>
</p>

## USB profiles

Choose role and format in [EsperdyneConfig.h](EsperdyneConfig.h), or override them at build time. Source default is **192 kHz mono duplex**. The rotary boot switch selects normal versus USB operation; it does not select a USB profile.

| Format | Value | Rate | Channels per active USB direction | Roles |
|---|---:|---:|---:|---|
| `USB_MONO_192K` | 1 | 192 kHz | 1 | Mic, speaker, duplex |
| `USB_STEREO_96K` | 2 | 96 kHz | 2 | Mic, speaker, duplex |
| `USB_STEREO_48K` | 3 | 48 kHz | 2 | Mic, speaker, duplex |
| `USB_STEREO_192K` | 4 | 192 kHz | 2 | Mic or speaker only |

Role values: `USB_MIC=1`, `USB_SPEAKER=2`, `USB_DUPLEX=3`. All samples are signed 16-bit. Stereo192 duplex is rejected at build time: its audio payload alone would be 12.288 Mbps, exceeding the S3's 12 Mbps USB bus. Device names identify role/rate, for example **Esperdyne Mic 192k Stereo**. Device identities distinguish the available channel layouts.

ADC and DAC run natively at the selected rate; capture is not downsampled. Mono192 captures one selected ADC slot and duplicates mono playback to both DAC channels. Stereo profiles retain both inputs and independent left/right playback. Sampling limits are 24/48/96 kHz at 48/96/192 kHz respectively; usable analogue/filter bandwidth is narrower. Only I2S directions needed by the role are enabled. USB mode has no direct microphone-to-headphone monitoring.

<p align="center">
  <img src="images/IMG_2343.jpeg" alt="ESPERDYNE USB screen showing FULL DUPLEX at 192 kHz, mono, 16-bit, with microphone level bars at the edges" width="640">
  <br>
  <em>USB status identifies the role and format. This example shows 192 kHz mono full duplex; solid bars indicate input, while dotted playback bars appear alongside them when output audio is present.</em>
</p>

### Match WM8782 hardware to the rate

| Sample rate | WM8782 FSAMPEN | MCLK | MCLK/sample-rate ratio |
|---|---|---:|---:|
| 48 kHz | Low | 24.576 MHz | 512 |
| 96 kHz | High | 24.576 MHz | 256 |
| 192 kHz | High-impedance | 24.576 MHz | 128 |

The firmware does not drive FSAMPEN. WM8782 must also use I2S/slave/16-bit hardware settings. **Normal field mode always uses 192 kHz**, so restore its ADC hardware setting before normal use. PCM5102 uses three-wire I2S with no MCLK connection.

### USB playback volume and meters

In speaker/duplex mode, each rotary detent changes local playback attenuation by 5%. Volume stops at 0/100%; excess turns at an endpoint are discarded, so one click back from 100% gives 95%. It starts at 100% per boot. The VOLUME screen shows a percentage and horizontal bar, returning to USB status after three seconds without a turn. The host's volume setting is unchanged; effective playback is host gain × local gain, with host mute still applied and changes smoothed. Mic-only has no local playback-volume control.

Solid edge bars show raw microphone input; dotted bars show final left/right DAC PCM after host gain/mute and local volume. Mic-only has solid bars, speaker-only dotted bars. Duplex shows solid input bars at each edge and dotted output bars immediately inside them. Meters remain live on status and volume screens, using the same scale/decay as normal mode. Mono capture meters still show both physical ADC slots, although only one is sent over USB; mono playback bars match because DAC output is duplicated.

### Programming and diagnostics

Use native USB for audio. The COM connector is a separate UART bridge.

**Stereo192 microphone-only intentionally has no native USB serial port.** Its 768-byte audio IN FIFO needs the available USB memory. Diagnostics use UART/COM. To upload again through native USB, hold BOOT, tap RESET/EN, then release BOOT. This uses the ESP32 BOOT button, not the rotary knob. Absence from Arduino's serial-port list in this profile is expected.

Other profiles retain CDC diagnostics at 115200 baud. `l`/`r` select the mono capture slot; stereo always sends both. `t` requests a three-second 1 kHz DAC test tone at −30 dBFS before playback attenuation, when output is enabled. Status reports contain audio/buffer counters, gain, FIFO allocation and local volume.

## Hardware pins

ESP32-S3 with 16 MB flash, 8 MB OPI PSRAM, WM8782 ADC, PCM5102 DAC and SSD1306 128×32 OLED.

| Function | GPIO |
|---|---|
| ADC BCLK / WS / DIN / MCLK | 39 / 41 / 40 / 42 |
| DAC BCLK / WS / DOUT | 15 / 17 / 16 |
| Rotary A / B / push | 6 / 5 / 4 |
| Channel-2 tuning / mode / OLED / record buttons | 1 / 2 / 3 / 7 |
| SD CS / MOSI / MISO / SCK | 10 / 11 / 13 / 12 |

OLED uses `Wire` board-default SDA/SCL and address 0x3C; check board defaults when adapting hardware. Buttons are active-low with pull-ups. I2S initialisation failure is shown on the normal-mode OLED.

## Installation and build

Tested versions: Arduino ESP32 core **3.3.8**, bundled TinyUSB **0.20.1**, patched AudioTools **1.3.0**, Adafruit GFX **1.12.6**, SSD1306 **2.5.16**, BusIO **1.17.4**, SdFat **2.3.0**. Use the supplied patched AudioTools, not an unmodified library with the same version number.

Arduino IDE: ESP32S3 Dev Module; USB Mode **USB-OTG (TinyUSB)**; CDC On Boot **Disabled**; Flash Size **16 MB**; PSRAM **OPI PSRAM**. Install the listed display/SD dependencies and the supplied AudioTools library. Open the sketch whose filename matches its containing folder. Use the listed core version: the USB configuration depends on its bundled TinyUSB version.

Open `esperdyne-v1.2.ino` in Arduino IDE, or use the command-line tools below. Keep the sketch folder named `esperdyne-v1.2`.

From any directory:

```sh
python3 /path/to/esperdyne-v1.2/tools/check.py
python3 /path/to/esperdyne-v1.2/tools/build.py --format mono192 --role duplex
python3 /path/to/esperdyne-v1.2/tools/build.py --format stereo192 --role mic
```

Replace the example path with your local copy. Install `arduino-cli` or use Arduino IDE's bundled CLI; the build helper also accepts `ARDUINO_CLI`. External core/display/SD dependencies must match the versions above. Optional `--output /path/to/build` chooses an output directory. `tools/check.py` requires Python 3 and a C++17 compiler named `c++`; it uses temporary files and does not require the board. Neither helper uploads firmware.

For Arduino IDE, install the supplied `vendor/arduino-audio-tools` as an Arduino library along with the pinned dependencies. Avoid another AudioTools installation overriding the patched copy. Open the main sketch and select the settings above.

For test results, see [VALIDATION.md](VALIDATION.md) and the [test evidence](tests/evidence/README.md). Library version and patch details are in [vendor/PROVENANCE.md](vendor/PROVENANCE.md). Build results and checksums are recorded in [PACKAGE-CHECKS.json](PACKAGE-CHECKS.json).

## Testing and licences

[VALIDATION.md](VALIDATION.md) lists the completed audio, recording, display and software checks, with their coverage and limitations. The 96 kHz stereo full-duplex profile has also passed a functional check with Chirps on iPad. Read it when selecting a configuration or evaluating recording performance.

Ravi Umadi is the author of Esperdyne.

- **Software and firmware:** GNU General Public License v3.0 (`GPL-3.0-only`).
- **Documentation, including this guide, the operating manual and figures:** Creative Commons Attribution–ShareAlike 4.0 International (`CC-BY-SA-4.0`).
- **Hardware designs:** CERN Open Hardware Licence v2, Strongly Reciprocal (`CERN-OHL-S`).

See [LICENSE.md](LICENSE.md) for the applicable terms. AudioTools is by Phil Schatzmann and retains its upstream GPLv3 licence and attribution. Original author attribution is preserved.
