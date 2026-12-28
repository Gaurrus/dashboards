#pragma once

#include <Arduino.h>
#include <TinyGPSPlus.h>

// NMEA GPS receiver (u-blox NEO-6M and compatible) on a hardware UART.
//
// Speed is reported valid only while the receiver has a location fix and the
// last speed sentence is younger than `holdMs` (3 s by default). This keeps the
// speedometer steady through short outages instead of dropping to a false zero.
class GpsSpeed {
 public:
  explicit GpsSpeed(uint8_t uartNum = 1);

  void begin(int rxPin, int txPin, uint32_t baud = 9600, uint32_t holdMs = 3000);

  // Reinitialize the UART after light sleep without losing parser state.
  void restart();
  void poll();

  bool speedValid() const { return speedValid_; }
  float speedKmh() const { return speedKmh_; }
  bool fixValid() const { return fixValid_; }

  uint32_t satellites() const { return satellites_; }
  uint32_t speedAgeMs() const { return speedAgeMs_; }
  uint32_t sentences() const { return sentences_; }
  uint32_t checksumErrors() const { return checksumErrors_; }
  uint32_t charsProcessed() const { return charsProcessed_; }

 private:
  HardwareSerial serial_;
  TinyGPSPlus gps_;
  int rxPin_ = -1;
  int txPin_ = -1;
  uint32_t baud_ = 9600;
  uint32_t holdMs_ = 3000;
  float speedKmh_ = 0.0f;
  bool speedValid_ = false;
  bool fixValid_ = false;
  uint32_t satellites_ = 0;
  uint32_t speedAgeMs_ = 0xFFFFFFFFU;
  uint32_t sentences_ = 0;
  uint32_t checksumErrors_ = 0;
  uint32_t charsProcessed_ = 0;
};
