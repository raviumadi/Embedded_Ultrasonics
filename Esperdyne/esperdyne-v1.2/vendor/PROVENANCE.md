# AudioTools version and patches

Upstream: [Phil Schatzmann's Arduino Audio Tools](https://github.com/pschatzmann/arduino-audio-tools).

- Library metadata version: **1.3.0**.
- Base commit: `c0d50d9206ceca80d2ac3f6c3d0a63c71a3fe508`.
- Local changes: [audio-tools-local.patch](audio-tools-local.patch).
- Licence: [upstream GPLv3 text](arduino-audio-tools/License.txt).

This version adds ESP32-S3 ISO-IN recovery, separate capture/playback controls and decibel-to-amplitude conversion. Use the supplied library when building Esperdyne V1.2; a stock installation with the same version number does not contain these changes.

The complete Arduino source tree and build metadata are included. Upstream examples and documentation are available from the upstream repository. The library requires no nested Git checkout or submodule. Individual file checksums are listed in `../SHA256SUMS`.
