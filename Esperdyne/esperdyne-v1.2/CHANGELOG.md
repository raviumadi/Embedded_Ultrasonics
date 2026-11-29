# Changelog

## V1.2 — development candidate, 29 November 2026

- Add normal/USB dual boot with rotary hold and stable-release gate.
- Add 11 USB audio profiles: mono192 all roles, stereo48/96 all roles, stereo192 mic/speaker; reject stereo192 duplex.
- Add independent local playback volume in 5% bounded steps and dedicated OLED bar.
- Add MX-PT/ST-PT pass-through alongside MX-HT/ST-HT; retain tuning across mode changes.
- Correct WM8782 clocking and explicit three-wire DAC initialisation.
- Replace USB encoder interrupts with a checked 1 ms polling task.
- Add continuously refreshed vertical input meters, solid USB input and dotted USB output meters.
- Preserve raw five-second stereo192 SD recording and original source attribution.
- Include patched AudioTools, pinned dependencies, portable tests and audio test results.

## V1.1 — published instrument

Dual-channel heterodyne monitoring and five-second ring-buffer WAV recording. The publication version is archived in Zenodo.

## Configurable startup default

- Added `ESPERDYNE_DEFAULT_USB` and the build helper’s `--boot normal|usb` option.
- Holding the rotary knob selects the opposite startup mode; both held-button paths wait for stable release before initialising audio or controls.
- Added 52 host regression cases across both defaults and rejection of invalid settings.
