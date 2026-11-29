# ESPERDYNE V1.2 — test results

Test date: 29 November 2026. Test hardware: ESP32-S3, WM8782 ADC, PCM5102 DAC and SSD1306 OLED. USB hosts: macOS and iPad (Chirps). Results apply to the tested firmware revisions and hardware configuration.

## Completed device checks

| Area | Result and evidence |
|---|---|
| Normal startup and HT audio | Normal boot and heterodyne headphone output passed an operational listening check. |
| USB boot gate | Rotary hold, release prompt and USB start after release passed operational checks. |
| Normal listening modes | MX-HT/ST-HT/MX-PT/ST-PT passed operational listening checks. PT volume lock/frequency hiding and HT edit-state restoration also have source-level regression checks. |
| Local USB volume | 5% steps, endpoint behaviour and immediate reversal from 100% passed operational checks with audible playback. |
| Normal OLED | Mode/title alignment and continuously responding vertical input meters passed visual checks. |
| USB OLED meters | Solid input bars, dotted output bars and both pairs in duplex passed operational visual checks. |
| SD rooftop recording | REC024.WAV: valid 5.000 s, 192 kHz stereo16, 960,000 frames; ultrasonic calls on both inputs, no full-scale clipping or long zero-filled gaps. Peaks −50.40/−48.80 dBFS. |
| iPad/Chirps | Combined V1.2 firmware passed a 96 kHz stereo full-duplex functional test with Chirps on iPad. Earlier standalone USB mic/duplex checks also passed. |

## USB profile evidence

All rates use native ADC/DAC I2S; no software capture downsampling. All samples are 16-bit. Hardware results below refer to the exact tested images; the recorded image hashes and evidence summaries identify each tested revision.

| Format and role | Completed Mac/prototype check |
|---|---|
| 192 kHz mono mic | One input/no output; 10.013 s captured, mute interval exactly silent, gain response checked, no clipping; DAC inactive and observed ADC overruns zero. |
| 192 kHz mono speaker | One output/no input; tones and rotary loudness passed listening checks; control requests succeeded, ADC inactive, observed buffer errors zero. |
| 192 kHz mono duplex | Simultaneous input/output and encoder-volume run confirmed; 51 active status reports, observed buffer errors zero. |
| 96 kHz stereo mic | Two inputs/no output; 10.021 s quiet capture, mute interval silent, no clipping; unused direction inactive, observed buffer errors zero. This quiet capture is not a sensitivity measurement. |
| 96 kHz stereo speaker | Two outputs/no input; left/right tones and rotary loudness passed listening checks; host controls succeeded, observed buffer errors zero. |
| 96 kHz stereo duplex | 26.112 s stereo capture during separate left/right playback. Left/right routing and stable operation passed listening checks. Peaks 1623/1296, no clipping; channel-2 mute left channel 1 live; observed buffer errors zero. |
| 48 kHz stereo mic | Two inputs/no output; 10.027 s quiet capture, mute interval silent, no clipping; observed buffer errors zero. This quiet capture is not a sensitivity measurement. |
| 48 kHz stereo speaker | Left/right playback and rotary loudness passed listening checks; two outputs/no input, observed buffer errors zero. |
| 48 kHz stereo duplex | 26.059 s simultaneous capture/playback; Left/right routing and stable operation passed listening checks. Peaks 1526/657, no clipping, channel-2 mute isolated that input; observed buffer errors zero. |
| 192 kHz stereo mic | 29.992 s deliberate key-jingling capture, 5,758,464 frames, two inputs/no output, peaks 2962/2894, no clipping, exact silence in checked mute interval, host control requests succeeded. No native CDC; hardware FIFO/overrun counters were not collected. |
| 192 kHz stereo speaker | Two outputs/no input at 192 kHz; left/right playback, rotary volume and dotted bars passed operational checks. Fourteen-second playback test, host controls succeeded, observed buffer errors zero; RX FIFO 221 words below TX floor 222. |

“Buffer errors zero” refers to sampled OUT-drop, ADC-overrun, DAC-underrun and I2S-write-error counters where logs were collected. ISO-IN failures at start/stop were recorded separately. Successful captures do not prove zero upstream frame loss. The mute intervals in recordings are deliberate control tests.

### iPad and Chirps: 96 kHz duplex

V1.2 with the current 96 kHz stereo full-duplex firmware passed an operator functional check with Chirps on iPad. The uploaded application hash was verified before testing. This confirms the combined firmware workflow at that profile; it does not establish every USB profile on iPad. Chirps records one selected input channel at a time, although the USB device exposes two inputs and two outputs.

No device telemetry or recording file was collected for quantitative analysis of this iPad run. The iPad model and operating-system/app versions were not recorded. The [functional test record](tests/evidence/ipad_chirps_stereo96_duplex.json) identifies the firmware image and test scope.

### Revision coverage

Operational results were collected across V1.2 firmware revisions. The current 96 kHz duplex image, including level meters, passed a functional check with Chirps on iPad. The latest 96 kHz mic-only/speaker-only images passed compile/software checks; their corresponding earlier audio revisions were tested on macOS. The stored mono192 mic/speaker binaries do not include the level meters; current source supports them.

## Source-level regression checks

Checks compile the actual selected functions/classes against host hardware stubs. They verify behaviour, not electrical performance.

| Check | Coverage |
|---|---|
| Startup | 26 boot selection/release cases: bounce, indefinite hold, stable release, no early USB start, latched mode and missing OLED. |
| Encoder worker | 1 ms task, checked allocation, no GPIO ISR decoder, 5% detents/limits and mic-only exclusion. |
| Playback volume/UI | Direction, bounce, no windup, immediate reversal, independent gain, host mute, smooth gain ramps, three-second screen return and timer rollover. |
| Listening DSP/UI | 20,000 HT frames match the prior algorithm exactly; 6,000 PT frames check gain, mixing, channels and phase. Four-state labels, blank PT fields, V lock, edit restoration and button actions. |
| Capture | Native mono slot and stereo channel mapping, independent gains, complete frame/packet sizes at all four formats, including stereo192. |
| Stereo playback | FIFO frame alignment, independent gain/mute and shared resampling phase at stereo48/96/192. |
| Normal meters | Independent 20 Hz cadence, peaks/decay, silence, display-off and timer rollover. |
| USB meters | Independent peak handoff/reset, full-scale magnitude, decay, solid/dotted styles and edge coordinates for all roles. |
| Configuration | Eleven allowed combinations; stereo192 duplex rejected before build. |

## Hardware/configuration constraints

WM8782 FSAMPEN must match USB capture rate: low=48, high=96, high-impedance=192 kHz. Normal mode always requires 192 kHz. MCLK=24.576 MHz at 512/256/128fs. These straps are not controlled by firmware.

Stereo192 mic omits USB CDC to fit the hardware FIFO: 45 RX + 16 control TX + 192 audio TX words = 253/256 words. Diagnostics use UART/COM. Manual BOOT + RESET/EN is required to re-enter native programming mode from this profile. Stereo192 speaker retains CDC; stereo192 duplex exceeds the 12 Mbps USB payload budget and is unsupported.

## Test coverage limits

- **SD recording:** one five-second stereo192 rooftop recording was analysed. Mode-by-mode filename sequencing, save/resume and extended recording tests are not part of this result set.
- **Continuity:** the recorded runs establish operation over their stated durations. Long-duration loss-free capture, repeated cold-start reliability and exhaustive USB-without-SD tests have not been established.
- **Platforms:** macOS has the profile coverage listed above. The combined V1.2 96 kHz stereo duplex profile passed a functional test with Chirps on iPad. Other final iPad profiles, including 48 kHz duplex, and Android compatibility have not been verified.
- **Analogue performance:** calibrated sensitivity, frequency response, channel isolation and electrical clock measurements were not performed. Sample-rate transport does not establish microphone bandwidth or sound-pressure calibration.

## Software and build verification

Nine source-level regression suites passed, including all eleven supported profile configurations. Five complete builds passed with the supplied patched AudioTools library: mono192 duplex, stereo192 mic, stereo192 speaker, stereo96 duplex and stereo48 speaker. These cover all sample rates and the distinct USB role/FIFO configurations. The remaining six combinations passed configuration/software checks rather than an additional full compile in this verification run.

Compiled headers and dependency sources matched the distributed source. Detailed build hashes are recorded in `PACKAGE-CHECKS.json` in the standalone distribution; file checksums are in `SHA256SUMS`.

## Configurable startup default

Both startup defaults pass 52 host regression cases in total, covering mode routing, held-knob waiting, debouncing, stable release, latched selection and operation without an OLED. Invalid default settings are rejected at compilation. USB-default 192 kHz mono duplex uploaded with all written sections verified and enumerated on macOS as one input and one output at 192 kHz. The operator confirmed direct USB startup with the knob released, the normal-mode release prompt and held-button waiting on override, and working normal-mode heterodyne audio after release. USB-default 96 kHz stereo duplex also compiled successfully. USB capture/playback was not repeated for this revision. See [startup evidence](tests/evidence/usb_default_boot.json). Earlier device evidence above applies to the previously tested revisions.
