#pragma once
// 0: normal startup; 1: USB startup. Holding the rotary knob selects the other mode.
#ifndef ESPERDYNE_DEFAULT_USB
#define ESPERDYNE_DEFAULT_USB 0
#endif
#if ESPERDYNE_DEFAULT_USB != 0 && ESPERDYNE_DEFAULT_USB != 1
#error ESPERDYNE_DEFAULT_USB must be 0 or 1
#endif
#define USB_MIC 1
#define USB_SPEAKER 2
#define USB_DUPLEX 3
// Change this one setting, or pass -DUSB_AUDIO_ROLE=1/2/3 at build time.
#ifndef USB_AUDIO_ROLE
#define USB_AUDIO_ROLE USB_DUPLEX
#endif
#if USB_AUDIO_ROLE != USB_MIC && USB_AUDIO_ROLE != USB_SPEAKER && USB_AUDIO_ROLE != USB_DUPLEX
#error USB_AUDIO_ROLE must be USB_MIC, USB_SPEAKER or USB_DUPLEX
#endif
constexpr bool USB_HAS_INPUT = USB_AUDIO_ROLE != USB_SPEAKER;
constexpr bool USB_HAS_OUTPUT = USB_AUDIO_ROLE != USB_MIC;
constexpr int BOOT_ROTARY_SW_PIN = 4; // Active-low; external switch to ground.

// USB format is independent of the mic/speaker/duplex role.
#define USB_MONO_192K 1
#define USB_STEREO_96K 2
#define USB_STEREO_48K 3
#define USB_STEREO_192K 4
#ifndef USB_AUDIO_FORMAT
#define USB_AUDIO_FORMAT USB_MONO_192K
#endif
#if USB_AUDIO_FORMAT != USB_MONO_192K && USB_AUDIO_FORMAT != USB_STEREO_96K && USB_AUDIO_FORMAT != USB_STEREO_48K && USB_AUDIO_FORMAT != USB_STEREO_192K
#error USB_AUDIO_FORMAT must be a supported mono/stereo rate profile
#endif
#if USB_AUDIO_FORMAT == USB_STEREO_192K && USB_AUDIO_ROLE == USB_DUPLEX
#error 192 kHz stereo is supported only for microphone-only or speaker-only; duplex exceeds USB full-speed bandwidth
#endif
constexpr unsigned USB_SAMPLE_RATE = (USB_AUDIO_FORMAT == USB_MONO_192K || USB_AUDIO_FORMAT == USB_STEREO_192K) ? 192000 : (USB_AUDIO_FORMAT == USB_STEREO_96K ? 96000 : 48000);
constexpr unsigned USB_CHANNELS = USB_AUDIO_FORMAT == USB_MONO_192K ? 1 : 2;
