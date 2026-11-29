#pragma once
#include <cstdint>

// Full quadrature detents, matching the original Esperdyne encoder direction.
// Completed detents are always consumed, even at a volume limit: no wind-up.
class LocalVolumeEncoder {
 public:
  void reset(uint8_t state, uint8_t percent = 100) {
    previous_ = state & 3;
    quarterSteps_ = 0;
    percent_ = percent > 100 ? 100 : percent;
  }
  bool update(uint8_t state) {
    state &= 3;
    const uint8_t changed = previous_ ^ state;
    if (!changed) return false;
    if (changed == 3) { // Missed/invalid two-bit transition; discard partial turn.
      previous_ = state;
      quarterSteps_ = 0;
      return false;
    }
    quarterSteps_ += ((previous_ >> 1) ^ (state & 1)) ? -1 : 1;
    previous_ = state;
    if (quarterSteps_ <= -4) {
      quarterSteps_ = 0;
      percent_ = percent_ >= 95 ? 100 : percent_ + 5;
      return true;
    }
    if (quarterSteps_ >= 4) {
      quarterSteps_ = 0;
      percent_ = percent_ <= 5 ? 0 : percent_ - 5;
      return true;
    }
    return false;
  }
  uint8_t percent() const { return percent_; }
 private:
  uint8_t previous_ = 0;
  int8_t quarterSteps_ = 0;
  uint8_t percent_ = 100;
};
