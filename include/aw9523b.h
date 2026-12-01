#pragma once

#include <Arduino.h>
#include <driver/i2c.h>

// AW9523B 16-channel I2C GPIO expander (Waveshare AW9523B IO Expansion Board).
//
// The driver expects the board I2C bus to be already installed (the Waveshare
// display panel installs the legacy ESP-IDF I2C driver on port 0 for the touch
// controller and CH422G). It does not call i2c_driver_install().
//
// Default wiring for the dashboard:
//   P0_0..P0_7 -> opto OUT1..OUT8 (active-low inputs)
//   P1_0..P1_2 -> opto OUT9..OUT11 (active-low inputs)
//   P1_7       -> buzzer NPN base (push-pull output)
//   P1_3..P1_6 -> spare
class Aw9523b {
 public:
  static constexpr uint8_t kDefaultAddress = 0x58;
  static constexpr uint8_t kRegChipId = 0x10;
  static constexpr uint8_t kChipId = 0x23;
  static constexpr uint16_t kPinBuzzer = 15;  // P1_7, bit 15 of the 16-bit map

  explicit Aw9523b(i2c_port_t port = I2C_NUM_0,
                   uint8_t address = kDefaultAddress);

  bool begin();
  bool present() const { return present_; }
  uint8_t address() const { return address_; }

  // Bit 0 = P0_0 ... bit 7 = P0_7, bit 8 = P1_0 ... bit 15 = P1_7.
  bool readInputs(uint16_t& bits);
  uint16_t lastInputs() const { return inputs_; }

  bool setBuzzer(bool on);

 private:
  bool writeReg(uint8_t reg, uint8_t value);
  bool readRegs(uint8_t reg, uint8_t* data, size_t len);

  i2c_port_t port_;
  uint8_t address_;
  bool present_ = false;
  uint8_t output1_ = 0;
  uint16_t inputs_ = 0xFFFF;
};
