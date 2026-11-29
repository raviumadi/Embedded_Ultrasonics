#pragma once
#include <cstdint>
#include <cmath>

class ListeningModes {
 public:
  enum Mode : uint8_t { MX_HT, ST_HT, MX_PT, ST_PT };
  Mode mode() const { return mode_; }
  bool passThrough() const { return mode_ == MX_PT || mode_ == ST_PT; }
  bool mixed() const { return mode_ == MX_HT || mode_ == MX_PT; }
  bool frequencyEditing() const { return !passThrough() && editFrequency_; }
  const char *label() const {
    switch (mode_) {
      case MX_HT: return "MX-HT";
      case ST_HT: return "ST-HT";
      case MX_PT: return "MX-PT";
      default: return "ST-PT";
    }
  }
  void next() {
    const bool wasPT = passThrough();
    mode_ = Mode((uint8_t(mode_) + 1) % 4);
    if (!wasPT && passThrough()) {
      savedHTEditFrequency_ = editFrequency_;
      editFrequency_ = false;
    } else if (wasPT && !passThrough()) editFrequency_ = savedHTEditFrequency_;
  }
  void toggleEdit() { if (!passThrough()) editFrequency_ = !editFrequency_; }

  struct StereoFrame { int16_t left, right; };
  StereoFrame process(int16_t left, int16_t right, float gain,
                      float stepLeft, float stepRight,
                      float &phaseLeft, float &phaseRight) const {
    float a = left / 32768.0f, b = right / 32768.0f;
    if (!passThrough()) {
      // Preserve the existing heterodyne gain, phase progression and clipping.
      a = a * 10.0f * cosf(phaseLeft);
      b = b * 10.0f * cosf(phaseRight);
      phaseLeft += stepLeft;
      phaseRight += stepRight;
      constexpr double twoPi = 6.28318530717958647692;
      if (phaseLeft > twoPi) phaseLeft -= twoPi;
      if (phaseRight > twoPi) phaseRight -= twoPi;
    }
    a = clip(a * gain);
    b = clip(b * gain);
    if (mixed()) {
      const int16_t mono = int16_t(clip((a + b) * 0.5f) * 32767.0f);
      return {mono, mono};
    }
    return {int16_t(a * 32767.0f), int16_t(b * 32767.0f)};
  }
 private:
  static float clip(float x) { return x < -1.0f ? -1.0f : (x > 1.0f ? 1.0f : x); }
  Mode mode_ = MX_HT;
  bool editFrequency_ = true;
  bool savedHTEditFrequency_ = true;
};

// One action per stable press/hold; a held button never cycles repeatedly.
class ListeningHoldButton {
 public:
  bool update(bool down, uint32_t now) {
    if (!down) { down_ = fired_ = false; return false; }
    if (!down_) { down_ = true; since_ = now; }
    if (!fired_ && uint32_t(now - since_) >= 500) {
      fired_ = true;
      return true;
    }
    return false;
  }
 private:
  bool down_ = false, fired_ = false;
  uint32_t since_ = 0;
};
class ListeningPressButton {
 public:
  bool update(bool down, uint32_t now) {
    if (down != raw_) { raw_ = down; changed_ = now; }
    if (raw_ != stable_ && uint32_t(now - changed_) >= 30) {
      stable_ = raw_;
      return stable_;
    }
    return false;
  }
 private:
  bool raw_ = false, stable_ = false;
  uint32_t changed_ = 0;
};
