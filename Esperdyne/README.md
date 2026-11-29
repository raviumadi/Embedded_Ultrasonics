# ESPERDYNE

**Published paper:** [ESPERDYNE: A Dual-Band Heterodyne Monitor and Ultrasound Recorder for Bioacoustic Field Surveys](https://doi.org/10.1111/2041-210x.70241).

**A portable ultrasound listener and full-spectrum field recorder for bioacoustics.**

ESPERDYNE lets you listen to ultrasonic activity through headphones and save short recordings for later analysis. Built around an ESP32-S3, it combines two microphone inputs, independently adjustable heterodyne tuning, a rotary control, an OLED display and microSD storage. V1.2 also turns the instrument into a USB microphone, speaker or audio interface.

<p align="center">
  <img src="../img/oshwa_esperdyne.png" alt="OSHWA certified open-source hardware — certification DE000166" width="420">
</p>

<p align="center">
  <img src="../img/esperdyne.jpg" alt="ESPERDYNE ultrasound listener and recorder" width="500">
</p>

## Listen, record and connect

- **Listen to ultrasound.** Heterodyne monitoring shifts a selected ultrasonic frequency range into the audible range. Tune the two inputs independently and listen in stereo or as a mixed signal.
- **Save a recent event.** A five-second buffer retains the original stereo microphone signal. Press RECORD to save it as a 192 kHz, 16-bit WAV file on microSD. The recording preserves the input before the headphone listening effect.
- **Monitor audible sound.** V1.2 adds mixed and stereo pass-through modes, alongside heterodyne listening.
- **Use USB audio.** V1.2 can send microphone audio to a host, play host audio through the DAC, or do both simultaneously. Live meters show input and playback activity, and the rotary knob controls local playback volume.

## Choose a firmware version

**V1.2 archived release:** [Zenodo V1.2 archive](https://doi.org/10.5281/zenodo.24649023).

| Feature | [V1.1](esperdyne-v1.1/README.md) | [V1.2](esperdyne-v1.2/README.md) |
|---|---|---|
| Purpose | Original firmware associated with the publication | Extended listening, display and USB functionality |
| Heterodyne listening | Mixed or stereo, independent tuning | MX-HT and ST-HT, independent tuning |
| Pass-through listening | — | MX-PT and ST-PT |
| Standalone recording | Five-second stereo WAV at 192 kHz, 16-bit | Five-second stereo WAV at 192 kHz, 16-bit |
| USB audio | — | Microphone, speaker or full duplex; profile selected before flashing |
| Live level indicators | — | Solid microphone bars; dotted USB playback bars |
| USB playback volume | — | Independent local control in 5% steps |

Choose **V1.1** when reproducing the instrument described in the publication. Choose **V1.2** for USB audio, pass-through listening and live level indicators. Each version has its own firmware, licence and user guide:

- **[V1.1 setup and user guide](esperdyne-v1.1/README.md)** — original controls, wiring, dependencies and recording operation.
- **[V1.2 setup and user guide](esperdyne-v1.2/README.md)** — startup selection, listening modes, USB configuration, level meters and build instructions.

[**V1.2 one-page operating guide (PDF)**](esperdyne-v1.2/docs/ESPERDYNE-V1.2-Quick-Reference.pdf) — annotated controls, listening modes, USB startup and level indicators.

## USB audio in V1.2

Connect the native USB port to an audio host. Hold the rotary button during reset, then release it at the on-screen prompt to enter USB mode. Starting with the knob released selects normal standalone operation by default. For USB-first builds, set `ESPERDYNE_DEFAULT_USB=1` before flashing: power-on then starts USB directly, and holding the knob selects normal mode after release. See [startup configuration](esperdyne-v1.2/README.md#choose-the-default-startup-mode).

| Sample rate and layout | Microphone only | Speaker only | Full duplex |
|---|:---:|:---:|:---:|
| 48 kHz stereo | ✓ | ✓ | ✓ |
| 96 kHz stereo | ✓ | ✓ | ✓ |
| 192 kHz mono | ✓ | ✓ | ✓ |
| 192 kHz stereo | ✓ | ✓ | — |

All profiles use 16-bit samples. The USB role and sample rate are selected in the firmware configuration before flashing; the rotary startup gesture selects normal or USB operation. The source defaults to 192 kHz mono full duplex.

**Match the WM8782 hardware sample-rate setting to the selected capture rate.** Normal standalone operation always uses 192 kHz. Stereo 192 kHz microphone mode exposes audio without a USB serial port; its guide explains how to enter programming mode again.

For configuration details and platform coverage, see the [V1.2 USB guide](esperdyne-v1.2/README.md#usb-profiles) and [test results](esperdyne-v1.2/VALIDATION.md).

## Use Esperdyne with Chirps on iPhone or iPad

[**Chirps**](https://chirps.biosonix.io/) is Ravi Umadi’s iOS bioacoustics app for live spectrograms, waveform viewing, audio monitoring and WAV recording. With V1.2 in USB mode, Esperdyne supplies the microphone signal while Chirps provides the display and recording controls.

### Connect and select the input

1. **Choose a microphone or full-duplex firmware profile.** Microphone-only sends input to Chirps; full duplex also allows monitoring audio to return through Esperdyne’s DAC. Speaker-only does not provide microphone input. Set the WM8782 hardware rate to match the firmware.
2. **Power Esperdyne and enter USB mode.** With the source-default startup setting, hold the rotary button during power-on/reset and release it when **RELEASE THE KNOB** appears. A USB-default build starts USB with the knob released.
3. **Connect the native USB port** to the iPhone or iPad using a data-capable connection. USB-C devices use a USB data cable; Lightning devices require a compatible USB host adapter and sufficient power. Connect the hardware before starting the app’s stream.
4. **Open Chirps and allow microphone access.** In **Settings → Input**, select the Esperdyne device. If it is absent, stop the stream and use the input refresh button. Select the input channel and a sample rate matching the firmware, such as **192 kHz** for a 192 kHz build.
5. **Start the stream and confirm the rate.** Check Chirps’ information bar or **Settings → Diagnostics → Actual Sample Rate**. The running rate should match the Esperdyne profile; a preferred rate alone does not establish the active rate. Watch the spectrogram or waveform, then use **Record** to save audio on the iPhone or iPad.

Chirps currently captures **one selected input channel at a time**. With a stereo Esperdyne profile, select the desired microphone in Chirps’ Input Channel setting. Stop the stream before changing input configuration. See the [Chirps input and hardware guide](https://chirps.biosonix.io/docs/audio-input-hardware/) and [getting-started guide](https://chirps.biosonix.io/docs/getting-started/) for app controls.

### Listen through Esperdyne

For headphone monitoring through Esperdyne, use a **full-duplex** profile and connect headphones to its output. In Chirps, use **Automatic** output routing and confirm that iOS has selected Esperdyne as the active output. Enable **HET** to hear ultrasound through heterodyne monitoring, or **PT** for audible-range pass-through, and adjust the app’s monitor gain. Esperdyne’s rotary knob provides additional local playback attenuation; the solid bars show microphone input and the dotted bars show the returned playback signal. Output routing depends on the route exposed by iOS; see the [Chirps monitoring guide](https://chirps.biosonix.io/docs/monitoring/).

For **192 kHz input and headphone output together**, select **192 kHz mono duplex**. For stereo full duplex, use **96 or 48 kHz**. USB-mode monitoring is performed by Chirps: Esperdyne’s normal standalone HT/PT controls are not active in USB mode. Recordings made in Chirps are saved by the app, rather than by Esperdyne’s standalone SD-recording function.

## Example field recording

A passing bat recorded with Esperdyne in Belgaum district, Karnataka. The figure shows channel 2 of the complete five-second, 192 kHz stereo recording, followed by waveforms and spectrograms of three 40 ms excerpts (A–C). The downward frequency sweeps reveal the ultrasonic calls in greater detail.

![Bat recording from Belgaum district, Karnataka: full five-second spectrogram and three enlarged call waveforms and spectrograms](../img/esperdyne-bat-recording.png)

The spectrograms share a 40 dB relative colour scale; the waveforms retain their original amplitudes. No filtering or separate normalisation of individual calls has been applied. View the [full-resolution figure](../img/esperdyne-bat-recording.png).

## Hardware

The instrument uses an **ESP32-S3 with 8 MB PSRAM and 16 MB flash**, a **WM8782 stereo ADC**, a **PCM5102 DAC**, a **128×32 SSD1306 OLED**, a microSD card and rotary/button controls. A battery-powered enclosure supports portable use; the native USB connection provides audio-host connectivity with V1.2.

<p align="center">
  <img src="../img/esperdyne_components.jpeg" alt="ESPERDYNE components, microphone inputs, ADC, DAC, controls and storage" width="500">
</p>

Pin assignments, component identification and version-specific setup are documented in the [V1.1 guide](esperdyne-v1.1/README.md) and [V1.2 guide](esperdyne-v1.2/README.md). Use the instructions for the firmware you intend to install.

## Getting started

1. **Choose a version** and read its hardware and wiring instructions.
2. **Install its dependencies** and select the documented ESP32-S3 board, flash and PSRAM settings. V1.2 requires the patched AudioTools library supplied in its `vendor/` folder.
3. **Open the matching sketch** in Arduino IDE: [esperdyne-v1.1.ino](esperdyne-v1.1/esperdyne-v1.1.ino) or [esperdyne-v1.2.ino](esperdyne-v1.2/esperdyne-v1.2.ino). Keep each sketch filename matched to its containing folder. V1.2 also includes command-line build tools.
4. **Set the ADC rate, flash and test** microphone input and headphone playback. Insert a microSD card for normal standalone operation; use the native USB connector for V1.2 USB audio.

Standalone recording saves short buffered clips and pauses capture while writing to SD. Sampling rate alone does not establish calibrated microphone sensitivity or frequency response. See the [V1.2 test results](esperdyne-v1.2/VALIDATION.md) for measured checks and coverage limits.

## Related resources

- [**Esperdyne V1.2: USB functionality and practical applications**](https://biosonix.io/Esperdyne-V1-2-USB/) — a practical guide to USB setup, recording and playback experiments, microphone adaptations, Chirps and Spectra, with an operating manual and example recording.

## Publication

Umadi, Ravi. ‘ESPERDYNE: A Dual-Band Heterodyne Monitor and Ultrasound Recorder for Bioacoustic Field Surveys’. *Methods in Ecology and Evolution* 17, no. 3 (2026): 768–77. [doi:10.1111/2041-210x.70241](https://doi.org/10.1111/2041-210x.70241).

V1.1 is the firmware associated with this publication and is archived separately in Zenodo. V1.2 extends the instrument with the features described above. Cite the publication when referring to the instrument, and identify the firmware version used in your work.

## Author and licences

Developed by **Ravi Umadi**. Hardware, software and documentation licences are listed in [LICENSE.md](LICENSE.md), with version-specific copies in each firmware folder. Third-party dependencies retain their own licences and attribution. V1.2 USB audio uses **Phil Schatzmann’s AudioTools**, including the supplied patches.

**Licences:** V1.2 firmware/software uses `GPL-3.0-only`; documentation and figures use `CC-BY-SA-4.0`; hardware designs use `CERN-OHL-S`. See the licence file for each version and the notices accompanying third-party libraries.

## Support this work

ESPERDYNE is developed as part of independent open-science work. If you find it useful for research, teaching or fieldwork, you can support its continued development and documentation.

[☕ Buy me a coffee](https://buymeacoffee.com/raviumadi)
