# Embedded Ultrasonics

**Open-source instruments for listening to, recording and studying animal sounds.**

This repository contains microcontroller firmware, hardware information and example recordings for bioacoustic fieldwork. The instruments support ultrasonic recording, heterodyne listening and acoustic playback, with different configurations for multichannel arrays, portable use and wireless triggering.

## Publications

- **BATSY4-PRO:** Umadi, Ravi. ‘BATSY4-PRO: An Open-Source Multichannel Ultrasound Recorder for Field Bioacoustics’. *BMC Ecology and Evolution*, September 2026. [doi:10.1186/s12862-026-02592-y](https://doi.org/10.1186/s12862-026-02592-y).
- **ESPERDYNE:** Umadi, Ravi. ‘ESPERDYNE: A Dual-Band Heterodyne Monitor and Ultrasound Recorder for Bioacoustic Field Surveys’. *Methods in Ecology and Evolution* 17, no. 3 (2026): 768–77. [doi:10.1111/2041-210x.70241](https://doi.org/10.1111/2041-210x.70241).

<p align="center">
  <img src="img/batsy4-pro.png" alt="BATSY4-PRO multichannel recorder" width="45%">
  <img src="img/esperdyne.jpg" alt="ESPERDYNE portable ultrasound listener and recorder" width="45%">
</p>

## Choose an instrument

| Project | Platform | Main uses | Documentation |
|---|---|---|---|
| **BATSY4-PRO** | Teensy 4.1 | Synchronised four-channel ultrasound recording and selectable headphone monitoring | [User guide](Batsy4-Pro/README.md) |
| **ESPERDYNE** | ESP32-S3 | Portable dual-channel listening and recording; V1.2 adds USB audio | [Overview and firmware versions](Esperdyne/README.md) |
| **Espertillio** | ESP32 | Single-channel heterodyne listening, WAV recording and synthetic FM/CF call playback | [User guide](Espertillio/README.md) |
| **Remote Trigger** | Two ESP32 boards using ESP-NOW | Wireless TAP/HOLD recording triggers for BATSY4-PRO | [Setup guide](remote_trigger/README.md) |

### BATSY4-PRO

BATSY4-PRO records four raw ultrasonic channels at **192 kHz, 16-bit PCM**. A five-second PSRAM ring buffer supports retrospective capture; TAP saves the recent buffer, while HOLD adds forward recording. Channel selection and listening effects affect monitoring rather than the four recorded channels.

Firmware **V1.1.0** provides selectable monitoring from Channels 1–4 or their summed **MX** signal, tunable heterodyne monitoring from 10–85 kHz, and **PT** pass-through for audible sound. Its 128×64 OLED and rotary control provide carrier, channel and volume selection.

- [Controls and wiring](Batsy4-Pro/README.md)
- [Components and bill of materials](Batsy4-Pro/BOM.md)
- [Source sketch](Batsy4-Pro/batsy4pro/batsy4pro.ino)
- [Precompiled Teensy firmware and upload instructions](Batsy4-Pro/firmware/readme.md)
- [Build information](Batsy4-Pro/firmware/BUILD_INFO.md)
- [Example field recordings](Batsy4-Pro/field_recordings/)
- **OSHWA certification:** [DE000165](https://certification.oshwa.org/de000165.html)

### ESPERDYNE

ESPERDYNE combines two ultrasonic microphone inputs, independent heterodyne tuning, headphone output, a 128×32 OLED and five-second buffered stereo WAV recording at **192 kHz, 16-bit PCM**.

| Version | Features | Guide |
|---|---|---|
| **V1.1** | Original published instrument: mixed/stereo heterodyne listening and SD recording | [V1.1 user guide](Esperdyne/esperdyne-v1.1/README.md) |
| **V1.2** | Adds mixed/stereo pass-through, live input meters and configurable USB microphone, speaker and full-duplex operation | [V1.2 user guide](Esperdyne/esperdyne-v1.2/README.md) |

V1.2 offers **11 USB configurations**: stereo microphone, speaker and full duplex at 48/96 kHz; mono microphone, speaker and full duplex at 192 kHz; and stereo microphone or speaker at 192 kHz. All use 16-bit samples. USB playback has independent local volume control in 5% steps. Solid bars indicate microphone input and dotted bars indicate playback output.

USB role and rate are chosen before flashing. The source defaults to normal startup: hold the rotary button during power-on/reset and release it at the prompt for USB. Set `ESPERDYNE_DEFAULT_USB=1` before flashing to start in USB instead; holding the knob then selects normal mode after release. See [startup configuration](Esperdyne/esperdyne-v1.2/README.md#choose-the-default-startup-mode). WM8782 hardware settings must match the capture rate; normal mode always uses 192 kHz. Stereo192 microphone mode has no native USB serial port and uses manual BOOT + RESET/EN or COM/UART for programming.

Esperdyne can provide USB audio to [**Chirps**](https://chirps.biosonix.io/) on iPhone or iPad for live spectrograms, monitoring and recording. See [connecting Esperdyne to Chirps](Esperdyne/README.md#use-esperdyne-with-chirps-on-iphone-or-ipad) for input selection, sample-rate checks and output routing.

- [Project overview and version comparison](Esperdyne/README.md)
- [V1.2 test results and coverage](Esperdyne/esperdyne-v1.2/VALIDATION.md)
- **OSHWA certification:** [DE000166](https://certification.oshwa.org/de000166.html)

V1.1 is the firmware associated with the Esperdyne publication and is archived separately in Zenodo. Cite the relevant paper and identify the firmware version when reporting work with these instruments.

### Espertillio

Espertillio is a single-channel ESP32 instrument for heterodyne listening, **192 kHz mono WAV recording**, and playback of synthetic **frequency-modulated (FM)** or **constant-frequency (CF)** calls. It includes configurable playback controls and experimental Doppler resampling. See the [Espertillio guide](Espertillio/README.md) for its hardware, controls and configuration.

### Remote Trigger

The remote-trigger system uses an ESP32 sender and receiver communicating over **ESP-NOW**. The receiver supplies trigger pulses to BATSY4-PRO's TAP/HOLD recording inputs, allowing recordings to be triggered away from the recorder. Follow the [remote-trigger wiring and setup guide](remote_trigger/README.md); it uses separate firmware for the sender and receiver.

## Getting started

1. **Clone the repository:**

   ```sh
   git clone https://github.com/raviumadi/Embedded_Ultrasonics.git
   ```

2. **Choose a project and firmware version.** Read that project's hardware, pin assignments and dependency requirements before connecting the components.
3. **Install the appropriate tools.** BATSY4-PRO uses the Teensy toolchain; the ESP32 instruments use Arduino ESP32 board support. Select the versions and settings specified by the project guide. Esperdyne V1.2 requires its supplied patched AudioTools library.
4. **Build or select the firmware.** Open the matching Arduino sketch, use the documented command-line tools, or follow the precompiled Teensy upload guide. Keep each `.ino` filename matched to its containing sketch folder.
5. **Check the recording setup.** Confirm power, microphone/ADC settings, storage and headphone output. Make a short recording and inspect its format and signal before field use.

## Recordings and USB audio

| Instrument or mode | Audio format | Storage or destination |
|---|---|---|
| BATSY4-PRO | Four-channel, 192 kHz, 16-bit PCM WAV | SD card |
| Esperdyne standalone, V1.1/V1.2 | Stereo, 192 kHz, 16-bit PCM WAV; five-second buffered clips | microSD card |
| Espertillio | Mono, 192 kHz, 16-bit PCM WAV | microSD card |
| Esperdyne V1.2 USB | Selected 48/96/192 kHz, mono/stereo profile, 16-bit samples | USB host; recording is controlled by the host application |

Esperdyne and Espertillio use `REC###.WAV` filenames; BATSY4-PRO example recordings use `BAT###.WAV`. Listening effects do not intentionally replace the raw input in the standalone recordings. Consult each guide for buffer behaviour and pauses during SD writes. USB channel layout and the host application's recording-channel selection are separate settings.

## Related software and resources

- [Zenodo V1.2 archive](https://doi.org/10.5281/zenodo.24649023) — the archived Esperdyne V1.2 firmware release.

- [**Esperdyne V1.2: USB functionality and practical applications**](https://biosonix.io/Esperdyne-V1-2-USB/) — a practical guide to USB setup, recording and playback experiments, microphone adaptations, Chirps and Spectra, with an operating manual and example recording.

- [**Spectra**](https://spectra.biosonix.io/) — a browser-based tool for browsing bioacoustic recordings, visualising spectrograms and spectra, and listening with normal or heterodyne playback.
- [**Chirps for iPhone and iPad**](https://chirps.biosonix.io/) — live spectrograms, waveforms, monitoring and WAV recording with compatible USB audio devices.
- [**Bat Reviewer**](https://github.com/raviumadi/Bat-Reviewer) — review and sort field recordings, with heterodyne listening on a computer.
- [Teensy 4.1](https://www.pjrc.com/store/teensy41.html), [Teensyduino](https://www.pjrc.com/teensy/td_download.html) and [Teensy Audio Library](https://www.pjrc.com/teensy/td_libs_Audio.html).
- [WM8782 ADC datasheet](https://statics.cirrus.com/pubs/proDatasheet/WM8782_v4.8.pdf).
- [ESP32 I2S documentation](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/i2s.html).
- [Arduino IDE](https://www.arduino.cc/en/software/).

## Author and licences

Developed by **Ravi Umadi**. See [LICENSE.md](LICENSE.md) and the licence file within each project/version for the applicable hardware, software and documentation terms. Third-party libraries retain their own licences and attribution.

The code is provided “as is”, without warranty. Field use involving wildlife should follow applicable regulations and ethical guidance. For enquiries about commercial development, contact the author through [BioSonix](https://biosonix.io/).

## Support this work

These instruments and their documentation are developed as part of independent open-science work. If they are useful for your research, teaching or fieldwork, you can support continued development.

[☕ Buy me a coffee](https://buymeacoffee.com/raviumadi)
