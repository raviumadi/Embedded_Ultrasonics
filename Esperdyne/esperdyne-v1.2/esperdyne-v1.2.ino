// Dual-boot Esperdyne: normal field instrument or 192 kHz USB audio.
// Firmware: GPL-3.0-only; original instrument by Ravi Umadi; AudioTools: GPLv3.
#include "EsperdyneConfig.h"
#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <SPI.h>
#include <SdFat.h>
#include <math.h>
#include "driver/i2s.h"
#include "esp_heap_caps.h"
#include <Fonts/FreeSerif9pt7b.h>        // for serif font
#include <Fonts/FreeSerifItalic9pt7b.h>  // for italic version
#include "UsbInterface.h"
#include "NormalEsperdyne.h"
#include "LocalVolumeEncoder.h"

// USB meters use raw ADC levels for input roles, post-gain PCM for speaker.
uint8_t usbMeterPixels[2][2]={{0,0},{0,0}}; // input/output, left/right
float usbMeterEnvelope[2][2]={{0,0},{0,0}};
void drawUsbMeters() {
  auto &d=normal_esperdyne::display;
  for(unsigned ch=0;ch<2;++ch) {
    const int edge=ch==0?0:d.width()-1;
    if(USB_HAS_INPUT) {
      const uint8_t height=usbMeterPixels[0][ch];
      if(height)d.drawFastVLine(edge,22-height,height,SSD1306_WHITE);
    }
    if(USB_HAS_OUTPUT) {
      const uint8_t height=usbMeterPixels[1][ch];
      {
        const int x=USB_AUDIO_ROLE==USB_DUPLEX ? (ch==0?2:d.width()-3) : edge;
        // Anchor alternating dots at the base so the pattern does not crawl.
        for(unsigned offset=0;offset<height;offset+=2)
          d.drawPixel(x,21-offset,SSD1306_WHITE);
      }
    }
  }
}
bool updateUsbMeters() {
  static uint32_t last=0;
  const uint32_t now=millis();
  if(uint32_t(now-last)<50)return false;
  last=now;
  uint16_t peaks[2][2];
  usb_interface::takeMeterPeaks(peaks[0],peaks[1]);
  for(unsigned direction=0;direction<2;++direction)
    for(unsigned ch=0;ch<2;++ch) {
      float &envelope=usbMeterEnvelope[direction][ch];
      envelope=fmaxf(float(peaks[direction][ch]),envelope*0.8f);
      const float db=20.0f*log10f(fmaxf(envelope,1.0f)/32768.0f);
      usbMeterPixels[direction][ch]=uint8_t(constrain((db+66.0f)*22.0f/66.0f,0.0f,22.0f)+0.5f);
    }
  return true;
}

// Fit the original Esperdyne serif face into the 128-pixel title row.
// Render to its true glyph bounds, then compact horizontally only if needed, preserving the full glyph height.
void drawUsbScreenContent(bool waitForRelease, bool selectUsb = true) {
  auto &d = normal_esperdyne::display;
  d.setRotation(2);
  d.clearDisplay();
  d.setTextColor(SSD1306_WHITE);
  d.setTextSize(1);
  d.setTextWrap(false);
  d.setFont(&FreeSerif9pt7b);
  int16_t x1, y1;
  uint16_t width, height;
  const char *title = selectUsb ? "ESPERDYNE USB" : "ESPERDYNE";
  d.getTextBounds(title, 0, 0, &x1, &y1, &width, &height);
  GFXcanvas1 titleCanvas(width, height);
  if (titleCanvas.getBuffer()) {
    titleCanvas.setFont(&FreeSerif9pt7b);
    titleCanvas.setTextColor(1);
    titleCanvas.setTextWrap(false);
    titleCanvas.setCursor(-x1, -y1);
    titleCanvas.print(title);
    const uint16_t targetWidth = min(width, uint16_t(d.width() - (USB_AUDIO_ROLE==USB_DUPLEX ? 8 : 4)));
    const uint16_t targetHeight = height;
    const int16_t left = (d.width() - targetWidth) / 2;
    for (uint16_t y = 0; y < targetHeight; ++y) {
      for (uint16_t x = 0; x < targetWidth; ++x) {
        // Preserve thin serif strokes when two source columns share a pixel.
        const uint16_t first = x * width / targetWidth;
        const uint16_t end = ((x + 1) * width + targetWidth - 1) / targetWidth;
        for (uint16_t sourceX = first; sourceX < end; ++sourceX) {
          if (titleCanvas.getPixel(sourceX, y)) {
            d.drawPixel(left + x, y, SSD1306_WHITE);
            break;
          }
        }
      }
    }
  } else {
    d.setFont();
    d.getTextBounds(title, 0, 0, &x1, &y1, &width, &height);
    d.setCursor((d.width() - width) / 2 - x1, 0);
    d.print(title);
  }
  d.setFont();
  if (waitForRelease) {
    const char *message = "RELEASE THE KNOB";
    d.getTextBounds(message, 0, 0, &x1, &y1, &width, &height);
    d.setCursor((d.width() - width) / 2 - x1, 21);
    d.print(message);
  } else {
    const char *labels[] = {
      USB_AUDIO_ROLE == USB_MIC ? "MICROPHONE" :
        (USB_AUDIO_ROLE == USB_SPEAKER ? "SPEAKER" : "FULL DUPLEX"),
      USB_AUDIO_FORMAT==USB_MONO_192K ? "192 kHz / MONO 16b" :
        (USB_AUDIO_FORMAT==USB_STEREO_192K ? "192 kHz / ST 16b" :
        (USB_AUDIO_FORMAT==USB_STEREO_96K ? "96 kHz / ST 16b" : "48 kHz / ST 16b"))
    };
    const int16_t rows[] = {14, 25};
    for (unsigned i = 0; i < 2; ++i) {
      d.getTextBounds(labels[i], 0, 0, &x1, &y1, &width, &height);
      d.setCursor((d.width() - width) / 2 - x1, rows[i]);
      d.print(labels[i]);
    }
  }
  if (!waitForRelease) drawUsbMeters();
  d.display();
}

void drawUsbScreen() { drawUsbScreenContent(false); }
void drawUsbReleaseScreen(bool selectUsb) { drawUsbScreenContent(true, selectUsb); }

// Mode selection stays latched while held. Yield until 50 ms of stable release;
// do not start USB, I2S or rotary interrupts while the boot button is pressed.
void waitForUsbKnobRelease() {
  unsigned releasedSamples = 0;
  while (releasedSamples < 10) {
    delay(5);
    if (digitalRead(BOOT_ROTARY_SW_PIN) == HIGH) ++releasedSamples;
    else releasedSamples = 0;
  }
}

// A dedicated polling task keeps turns responsive during OLED transfers.
// No GPIO interrupt callbacks or ISR-only locking are used.
bool usbOledReady = false;
LocalVolumeEncoder usbVolumeEncoder;
portMUX_TYPE usbEncoderMux = portMUX_INITIALIZER_UNLOCKED;
uint32_t usbEncoderEvents = 0;
void usbEncoderTask(void *) {
  TickType_t wake = xTaskGetTickCount();
  const TickType_t period = max(TickType_t(1), pdMS_TO_TICKS(1));
  for (;;) {
    const uint8_t state = (digitalRead(ENCODER_A_PIN) << 1) | digitalRead(ENCODER_B_PIN);
    if (usbVolumeEncoder.update(state)) {
      usb_interface::setLocalPlaybackVolume(usbVolumeEncoder.percent());
      portENTER_CRITICAL(&usbEncoderMux);
      ++usbEncoderEvents;
      portEXIT_CRITICAL(&usbEncoderMux);
    }
    vTaskDelayUntil(&wake, period);
  }
}
void beginUsbLocalControls() {
  if (!USB_HAS_OUTPUT) return;
  pinMode(ENCODER_A_PIN, INPUT_PULLUP);
  pinMode(ENCODER_B_PIN, INPUT_PULLUP);
  usbVolumeEncoder.reset((digitalRead(ENCODER_A_PIN) << 1) | digitalRead(ENCODER_B_PIN),
                         usb_interface::localPlaybackVolume());
  if (xTaskCreatePinnedToCore(usbEncoderTask, "USB encoder", 3072, nullptr, 1, nullptr, 0) != pdPASS) {
    usb_interface::Console.println("ENCODER TASK FAILED");
    if (usbOledReady) {
      auto &d = normal_esperdyne::display;
      d.setFont(); d.fillRect(0, 24, OLED_WIDTH, 8, SSD1306_BLACK);
      d.setCursor(0, 24); d.print("ENCODER TASK FAILED"); d.display();
    }
  }
}
void drawUsbVolumeScreen(uint32_t percent) {
  auto &d = normal_esperdyne::display;
  d.clearDisplay();
  d.setTextColor(SSD1306_WHITE);
  d.setTextSize(1);
  d.setTextWrap(false);
  d.setFont(&FreeSerif9pt7b);
  int16_t x1, y1;
  uint16_t width, height;
  d.getTextBounds("VOLUME", 0, 0, &x1, &y1, &width, &height);
  d.setCursor((d.width() - width) / 2 - x1, -y1);
  d.print("VOLUME");
  d.setFont();
  char label[5];
  snprintf(label, sizeof(label), "%lu%%", (unsigned long)percent);
  d.getTextBounds(label, 0, 0, &x1, &y1, &width, &height);
  d.setCursor((d.width() - width) / 2 - x1, 14);
  d.print(label);
  // The full 118-pixel interior fills at 100%; the outline stays visible at 0%.
  d.drawRect(4, 23, 120, 9, SSD1306_WHITE);
  const uint16_t fill = (118 * percent + 50) / 100;
  if (fill) d.fillRect(5, 24, fill, 7, SSD1306_WHITE);
  drawUsbMeters();
  d.display();
}
void tickUsbLocalControls() {
  const bool meterRefresh=updateUsbMeters();
  if (!USB_HAS_OUTPUT) {
    if(meterRefresh && usbOledReady)drawUsbScreen();
    return;
  }
  static uint32_t seen = 0, lastTurn = 0, lastDraw = 0;
  static bool showingVolume = false, dirty = false;
  const uint32_t now = millis();
  portENTER_CRITICAL(&usbEncoderMux);
  const uint32_t events = usbEncoderEvents;
  portEXIT_CRITICAL(&usbEncoderMux);
  if (events != seen) {
    seen = events;
    lastTurn = now;
    showingVolume = true;
    dirty = true;
  }
  // Limit OLED refresh to 25 Hz; audio playback runs in its own task.
  if (showingVolume && (dirty || meterRefresh) && uint32_t(now - lastDraw) >= 40) {
    if (usbOledReady) drawUsbVolumeScreen(usb_interface::localPlaybackVolume());
    lastDraw = now;
    dirty = false;
  }
  if (showingVolume && uint32_t(now - lastTurn) >= 3000) {
    showingVolume = false;
    if (usbOledReady) drawUsbScreen();
  } else if (!showingVolume && meterRefresh && usbOledReady) {
    drawUsbScreen();
  }
}

bool usbBoot = false;
void setup() {
  pinMode(BOOT_ROTARY_SW_PIN, INPUT_PULLUP);
  delay(30); // Allow the pull-up and switch contacts to settle.
  // Require a continuously held button over a short debounce window.
  bool knobHeld = digitalRead(BOOT_ROTARY_SW_PIN) == LOW;
  for (unsigned i=0; i<10; ++i) {
    delay(5);
    knobHeld = knobHeld && digitalRead(BOOT_ROTARY_SW_PIN) == LOW;
  }
  usbBoot = bool(ESPERDYNE_DEFAULT_USB) != knobHeld;
  if (usbBoot || knobHeld) {
    // The release prompt needs only the OLED, never SD or audio initialisation.
    Wire.begin();
    usbOledReady = normal_esperdyne::display.begin(SSD1306_SWITCHCAPVCC, 0x3C);
    if (knobHeld) {
      if (usbOledReady) drawUsbReleaseScreen(usbBoot);
      waitForUsbKnobRelease();
    }
  }
  if (usbBoot) {
    if (usbOledReady) drawUsbScreen();
    usb_interface::begin();
    beginUsbLocalControls();
  } else normal_esperdyne::setup();
}

void loop() {
  if(usbBoot) {
    tickUsbLocalControls();
    usb_interface::tick();
  }
  else normal_esperdyne::loop();
}
