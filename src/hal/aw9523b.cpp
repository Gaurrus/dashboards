#include "aw9523b.h"

#include <freertos/FreeRTOS.h>

namespace {
constexpr uint32_t kI2cTimeoutMs = 50;
}  // namespace

Aw9523b::Aw9523b(i2c_port_t port, uint8_t address)
    : port_(port), address_(address) {}

bool Aw9523b::begin() {
  uint8_t id = 0;
  if (!readRegs(kRegChipId, &id, 1) || id != kChipId) {
    present_ = false;
    return false;
  }

  // All pins in GPIO mode (not constant-current LED mode).
  if (!writeReg(0x12, 0xFF) || !writeReg(0x13, 0xFF)) {
    present_ = false;
    return false;
  }
  // P0 push-pull, default LED current range.
  if (!writeReg(0x11, 0x10)) {
    present_ = false;
    return false;
  }
  // P0 all inputs; P1_0..P1_6 inputs, P1_7 output (buzzer).
  if (!writeReg(0x04, 0xFF) || !writeReg(0x05, 0x7F)) {
    present_ = false;
    return false;
  }
  output1_ = 0x00;
  if (!writeReg(0x03, output1_)) {
    present_ = false;
    return false;
  }

  present_ = true;
  inputs_ = 0xFFFF;
  return true;
}

bool Aw9523b::readInputs(uint16_t& bits) {
  // Read the two input registers separately; do not rely on auto-increment.
  uint8_t p0 = 0;
  uint8_t p1 = 0;
  if (!readRegs(0x00, &p0, 1) || !readRegs(0x01, &p1, 1)) {
    return false;
  }
  inputs_ = static_cast<uint16_t>(p0) | (static_cast<uint16_t>(p1) << 8);
  bits = inputs_;
  return true;
}

bool Aw9523b::setBuzzer(bool on) {
  if (!present_) {
    return false;
  }
  if (on) {
    output1_ |= 0x80;
  } else {
    output1_ &= static_cast<uint8_t>(~0x80);
  }
  return writeReg(0x03, output1_);
}

bool Aw9523b::writeReg(uint8_t reg, uint8_t value) {
  i2c_cmd_handle_t cmd = i2c_cmd_link_create();
  i2c_master_start(cmd);
  i2c_master_write_byte(cmd, (address_ << 1) | I2C_MASTER_WRITE, true);
  i2c_master_write_byte(cmd, reg, true);
  i2c_master_write_byte(cmd, value, true);
  i2c_master_stop(cmd);
  const esp_err_t err =
      i2c_master_cmd_begin(port_, cmd, pdMS_TO_TICKS(kI2cTimeoutMs));
  i2c_cmd_link_delete(cmd);
  return err == ESP_OK;
}

bool Aw9523b::readRegs(uint8_t reg, uint8_t* data, size_t len) {
  if (data == nullptr || len == 0) {
    return false;
  }
  i2c_cmd_handle_t cmd = i2c_cmd_link_create();
  i2c_master_start(cmd);
  i2c_master_write_byte(cmd, (address_ << 1) | I2C_MASTER_WRITE, true);
  i2c_master_write_byte(cmd, reg, true);
  i2c_master_start(cmd);
  i2c_master_write_byte(cmd, (address_ << 1) | I2C_MASTER_READ, true);
  if (len > 1) {
    i2c_master_read(cmd, data, len - 1, I2C_MASTER_ACK);
  }
  i2c_master_read_byte(cmd, data + len - 1, I2C_MASTER_NACK);
  i2c_master_stop(cmd);
  const esp_err_t err =
      i2c_master_cmd_begin(port_, cmd, pdMS_TO_TICKS(kI2cTimeoutMs));
  i2c_cmd_link_delete(cmd);
  return err == ESP_OK;
}
