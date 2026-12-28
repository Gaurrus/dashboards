#include "gps_speed.h"

GpsSpeed::GpsSpeed(uint8_t uartNum) : serial_(uartNum) {}

void GpsSpeed::begin(int rxPin, int txPin, uint32_t baud, uint32_t holdMs) {
  rxPin_ = rxPin;
  txPin_ = txPin;
  baud_ = baud;
  holdMs_ = holdMs;
  // A 1 Hz NMEA burst is ~500 bytes; keep enough headroom for a busy UI task.
  serial_.setRxBufferSize(1024);
  serial_.begin(baud, SERIAL_8N1, rxPin, txPin);
}

void GpsSpeed::restart() {
  if (rxPin_ < 0) {
    return;
  }
  serial_.end();
  serial_.begin(baud_, SERIAL_8N1, rxPin_, txPin_);
}

void GpsSpeed::poll() {
  while (serial_.available() > 0) {
    gps_.encode(serial_.read());
  }

  fixValid_ = gps_.location.isValid() && gps_.location.age() <= 5000;
  const bool fresh = gps_.speed.isValid() && gps_.speed.age() <= holdMs_;
  speedValid_ = fixValid_ && fresh;
  if (speedValid_) {
    speedKmh_ = gps_.speed.kmph();
  }

  satellites_ = gps_.satellites.value();
  speedAgeMs_ = gps_.speed.age();
  sentences_ = gps_.sentencesWithFix();
  checksumErrors_ = gps_.failedChecksum();
  charsProcessed_ = gps_.charsProcessed();
}
