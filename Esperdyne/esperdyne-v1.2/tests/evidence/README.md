# Audio and recording test evidence

JSON summaries and USB host/device logs accompany the results in [VALIDATION.md](../../VALIDATION.md). Each summary describes a particular tested firmware revision. Image hashes identify those revisions; source paths inside summaries are provenance fields rather than files required to build the firmware.

| Files | Test |
|---|---|
| `mono192_*` | 192 kHz mono microphone, speaker and duplex operation |
| `stereo48_*` | 48 kHz stereo roles |
| `stereo96_*` | 96 kHz stereo roles |
| `stereo192_*` | 192 kHz stereo microphone and speaker operation |
| `ipad_chirps_stereo96_duplex.json` | Combined V1.2 stereo96 duplex functional check with Chirps on iPad |
| `usb_default_boot.json` | USB-default 192 kHz duplex upload, macOS enumeration and operator startup/heterodyne checks |
| `roof_sd.json` | Five-second stereo192 rooftop SD recording |

Stereo192 microphone mode has no USB serial interface, so its test contains audio/host-control results without hardware overrun counters. Muted intervals are deliberate host-control tests. The quiet stereo48/96 microphone captures establish streaming and control behaviour rather than sensitivity. The rooftop recording is a single-file format/signal check.

The iPad result is an operator functional check. It has no accompanying device telemetry or quantitative recording analysis; the macOS measurements remain separate.
