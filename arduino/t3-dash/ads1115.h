#pragma once

#include <Arduino.h>
#include <driver/i2c.h>

// Minimal ADS1115 driver for the dashboard's shared Waveshare I2C bus.
//
// The board I2C bus is installed by the display panel (legacy ESP-IDF I2C
// driver on port 0), the same bus used by the AW9523B driver. This class does
// not call i2c_driver_install().
//
// Default wiring (ADDR -> GND, address 0x48):
//   A0 <- battery divider (100k / 22k)
//   A1 <- coolant / CHT sender divider (2.2k pull-up)
//   A2 <- fuel sender divider (150R pull-up)
//   A3 <- LM2917 frequency-to-voltage output
class Ads1115 {
 public:
  static constexpr uint8_t kDefaultAddress = 0x48;
  static constexpr uint8_t kChannelCount = 4;
  static constexpr uint8_t kRegConversion = 0x00;
  static constexpr uint8_t kRegConfig = 0x01;

  explicit Ads1115(i2c_port_t port = I2C_NUM_0,
                   uint8_t address = kDefaultAddress);

  // Probe the chip by reading its config register.
  bool begin();
  bool present() const { return present_; }
  uint8_t address() const { return address_; }

  // Start one single-ended conversion on AIN0..AIN3. The result is read later
  // with readResult() after the ~8 ms conversion time (128 SPS, GAIN_ONE).
  bool startSingleEnded(uint8_t channel);
  bool readResult(float& volts);

 private:
  bool writeReg16(uint8_t reg, uint16_t value);
  bool readReg16(uint8_t reg, uint16_t& value);
  bool readRegs(uint8_t reg, uint8_t* data, size_t len);

  i2c_port_t port_;
  uint8_t address_;
  bool present_ = false;
};
