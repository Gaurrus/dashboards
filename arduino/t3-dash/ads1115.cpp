#include "ads1115.h"

#include <freertos/FreeRTOS.h>

namespace {
constexpr uint32_t kI2cTimeoutMs = 50;
constexpr uint16_t kConfigBase = 0x8383;  // OS=1, PGA=+-4.096V, single-shot, 128 SPS, comp off
constexpr float kVoltsPerLsb = 4.096f / 32768.0f;
}  // namespace

Ads1115::Ads1115(i2c_port_t port, uint8_t address)
    : port_(port), address_(address) {}

bool Ads1115::begin() {
  uint16_t config = 0;
  if (!readReg16(kRegConfig, config)) {
    present_ = false;
    return false;
  }
  present_ = true;
  return true;
}

bool Ads1115::startSingleEnded(uint8_t channel) {
  if (!present_ || channel >= kChannelCount) {
    return false;
  }
  // MUX[2:0]: 100 = AIN0, 101 = AIN1, 110 = AIN2, 111 = AIN3.
  const uint16_t mux = static_cast<uint16_t>((4u + channel) << 12);
  return writeReg16(kRegConfig, static_cast<uint16_t>(kConfigBase | mux));
}

bool Ads1115::readResult(float& volts) {
  if (!present_) {
    return false;
  }
  uint16_t raw = 0;
  if (!readReg16(kRegConversion, raw)) {
    return false;
  }
  volts = static_cast<int16_t>(raw) * kVoltsPerLsb;
  return true;
}

bool Ads1115::writeReg16(uint8_t reg, uint16_t value) {
  i2c_cmd_handle_t cmd = i2c_cmd_link_create();
  i2c_master_start(cmd);
  i2c_master_write_byte(cmd, (address_ << 1) | I2C_MASTER_WRITE, true);
  i2c_master_write_byte(cmd, reg, true);
  i2c_master_write_byte(cmd, static_cast<uint8_t>(value >> 8), true);
  i2c_master_write_byte(cmd, static_cast<uint8_t>(value & 0xFF), true);
  i2c_master_stop(cmd);
  const esp_err_t err =
      i2c_master_cmd_begin(port_, cmd, pdMS_TO_TICKS(kI2cTimeoutMs));
  i2c_cmd_link_delete(cmd);
  return err == ESP_OK;
}

bool Ads1115::readReg16(uint8_t reg, uint16_t& value) {
  uint8_t data[2] = {0, 0};
  if (!readRegs(reg, data, sizeof(data))) {
    return false;
  }
  value = (static_cast<uint16_t>(data[0]) << 8) | data[1];
  return true;
}

bool Ads1115::readRegs(uint8_t reg, uint8_t* data, size_t len) {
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
