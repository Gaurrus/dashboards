/*
 * VW T3 dashboard for Waveshare ESP32-S3-Touch-LCD-7.
 *
 * Arduino IDE:
 *   - board package: ESP32 by Espressif (3.x) or Waveshare ESP32-S3-Touch-LCD-7
 *   - board: ESP32S3 Dev Module, Flash 16MB, PSRAM OPI
 *   - USB CDC On Boot: Enabled (GPS uses UART0 pins on the UART2 header)
 *   - libraries: ESP32_Display_Panel, ESP32_IO_Expander, esp-lib-utils,
 *     LVGL 8.4.0, TinyGPSPlus
 */

#include <Arduino.h>
#include <Preferences.h>
#include <esp_display_panel.hpp>
#include <esp_sleep.h>
#include <lvgl.h>
#include <stdio.h>

#include "ads1115.h"
#include "aw9523b.h"
#include "calibration.h"
#include "config.h"
#include "demo_values.h"
#include "gps_speed.h"
#include "lvgl_v8_port.h"
#include "ui_lvgl.h"
#include "version.h"

using namespace esp_panel::drivers;
using namespace esp_panel::board;

namespace {

constexpr uint32_t CLOCK_SAVE_MS = 10UL * 60UL * 1000UL;
constexpr uint32_t INPUT_UPDATE_MS = 25;
constexpr uint32_t SLEEP_POLL_MS = 100;
constexpr uint64_t SLEEP_POLL_US = (uint64_t)SLEEP_POLL_MS * 1000ULL;
constexpr int LCD_RST_EXPANDER_PIN = 3;  // CH422G IO3, active-low reset
constexpr uint32_t ADC_CONVERSION_MS = 12;  // 128 SPS (~8 ms) + margin

// NEO-6M on the UART2 header. The board slide switch must route UART0
// (GPIO43/44) to this header, so debug logs go to native USB CDC instead.
constexpr int GPS_RX_PIN = 44;  // GPS TX -> ESP32 RX
constexpr int GPS_TX_PIN = 43;  // ESP32 TX -> GPS RX (optional)
constexpr uint32_t GPS_BAUD = 9600;
constexpr uint32_t GPS_HOLD_MS = 3000;

float gDemoTime = 0.0f;
float gOdometerKm = 0.0f;
bool gDemoMode = false;
bool gIoPresent = false;
bool gBuzzerOn = false;
uint32_t gLastBeepMs = 0;
GpsSpeed gGps;
Aw9523b gIo;
Ads1115 gAdc;
bool gAdcPresent = false;
bool gAdcConverting = false;
uint8_t gAdcConvertingChannel = 0;
uint8_t gAdcNextChannel = 0;
uint32_t gAdcStartMs = 0;
float gAdcVolts[Ads1115::kChannelCount] = {};
bool gAdcReadOk[Ads1115::kChannelCount] = {};
float gAdcBatteryV = 0.0f;
bool gAdcBatteryValid = false;
float gAdcCoolantC = 0.0f;
bool gAdcCoolantValid = false;
float gAdcFuelPct = 0.0f;
bool gAdcFuelValid = false;
float gAdcRpm = 0.0f;
bool gAdcRpmValid = false;
Board* gBoard = nullptr;
Backlight* gBacklight = nullptr;
bool gSleeping = false;
Preferences gPrefs;
String gSerialLine;
uint32_t gLastClockSaveMs = 0;
uint32_t gLastUpdateMs = 0;

// Opto outputs are open-collector active-low: 0 means the lamp/signal is on.
void applyIoInputs(Values& v, uint16_t io) {
  v.oilWarning = (io & (1u << 0)) == 0;
  v.chargeWarning = (io & (1u << 1)) == 0;
  v.highBeam = (io & (1u << 2)) == 0;
  v.lowBeam = (io & (1u << 3)) == 0;
  v.turnLeft = (io & (1u << 4)) == 0;
  v.turnRight = (io & (1u << 5)) == 0;
  v.glowPlug = (io & (1u << 6)) == 0;
  v.ignitionOn = (io & (1u << 7)) == 0;
  v.parkingBrake = (io & (1u << 8)) == 0;
  // bit 9 = oil pressure 1.8 bar (not shown in the UI yet)
  v.brakeFault = (io & (1u << 10)) == 0;
  v.fogLight = false;  // no fog-light input on the 11-channel opto board
}

void invalidateAdcChannel(uint8_t channel) {
  switch (channel) {
    case 0:
      gAdcBatteryV = 0.0f;
      gAdcBatteryValid = false;
      break;
    case 1:
      gAdcCoolantC = 0.0f;
      gAdcCoolantValid = false;
      break;
    case 2:
      gAdcFuelPct = 0.0f;
      gAdcFuelValid = false;
      break;
    case 3:
      gAdcRpm = 0.0f;
      gAdcRpmValid = false;
      break;
    default:
      break;
  }
}

void applyAdcChannel(uint8_t channel, float volts) {
  gAdcVolts[channel] = volts;
  gAdcReadOk[channel] = true;

  switch (channel) {
    case 0: {  // Battery divider 100k / 22k.
      const float batteryV =
          volts * (cfg::R_BAT_TOP + cfg::R_BAT_BOTTOM) / cfg::R_BAT_BOTTOM;
      gAdcBatteryValid = batteryV > 6.0f && batteryV < 20.0f;
      gAdcBatteryV = gAdcBatteryValid ? batteryV : 0.0f;
      break;
    }
    case 1: {  // Coolant / CHT sender with 2.2k pull-up.
      const float resistance = calib::resistanceFromDivider(
          volts, cfg::ADC_EXCITATION_V, cfg::R_REF_TEMP);
      if (resistance > 20.0f && resistance < 100000.0f) {
        gAdcCoolantC = calib::temperatureC(resistance);
        gAdcCoolantValid = true;
      } else {
        gAdcCoolantC = 0.0f;
        gAdcCoolantValid = false;
      }
      break;
    }
    case 2: {  // Fuel sender with 150R pull-up.
      const float resistance = calib::resistanceFromDivider(
          volts, cfg::ADC_EXCITATION_V, cfg::R_REF_FUEL);
      if (resistance > 2.0f && resistance < 1000.0f) {
        float pct = calib::fuelPercent(resistance);
        if (pct < 0.0f) {
          pct = 0.0f;
        } else if (pct > 100.0f) {
          pct = 100.0f;
        }
        gAdcFuelPct = pct;
        gAdcFuelValid = true;
      } else {
        gAdcFuelPct = 0.0f;
        gAdcFuelValid = false;
      }
      break;
    }
    case 3: {  // LM2917 F/V output -> engine RPM.
      const float v = volts < 0.0f ? 0.0f : volts;
      const float rpm =
          v / (cfg::RPM_FV_VOLTS_PER_HZ * cfg::RPM_FV_HZ_PER_RPM);
      if (rpm >= 0.0f && rpm <= 8000.0f) {
        gAdcRpm = rpm;
        gAdcRpmValid = true;
      } else {
        gAdcRpm = 0.0f;
        gAdcRpmValid = false;
      }
      break;
    }
    default:
      break;
  }
}

// Non-blocking round-robin ADC poll: one conversion completes every UI tick
// (~25 ms), so all four channels refresh every ~100 ms without blocking LVGL.
void pollAdc(uint32_t now) {
  if (!gAdcPresent) {
    return;
  }

  if (gAdcConverting) {
    if (now - gAdcStartMs < ADC_CONVERSION_MS) {
      return;
    }
    float volts = 0.0f;
    const uint8_t channel = gAdcConvertingChannel;
    if (gAdc.readResult(volts)) {
      applyAdcChannel(channel, volts);
    } else {
      gAdcReadOk[channel] = false;
      gAdcVolts[channel] = 0.0f;
      invalidateAdcChannel(channel);
    }
    gAdcConverting = false;
  }

  if (!gAdcConverting) {
    const uint8_t channel = gAdcNextChannel;
    if (gAdc.startSingleEnded(channel)) {
      gAdcConverting = true;
      gAdcConvertingChannel = channel;
      gAdcStartMs = now;
      gAdcNextChannel = (channel + 1) % Ads1115::kChannelCount;
    } else {
      gAdcReadOk[channel] = false;
      gAdcVolts[channel] = 0.0f;
      invalidateAdcChannel(channel);
      gAdcNextChannel = (channel + 1) % Ads1115::kChannelCount;
    }
  }
}

void applyAdcValues(Values& v) {
  if (!gAdcPresent) {
    return;
  }
  v.rpm = gAdcRpm;
  v.rpmValid = gAdcRpmValid;
  v.coolantC = gAdcCoolantC;
  v.coolantValid = gAdcCoolantValid;
  v.fuelPct = gAdcFuelPct;
  v.fuelValid = gAdcFuelValid;
  v.batteryV = gAdcBatteryV;
  v.batteryValid = gAdcBatteryValid;
  v.tempWarning = v.coolantValid && v.coolantC >= cfg::TEMP_WARN_C;
  v.fuelWarning = v.fuelValid && v.fuelPct <= cfg::FUEL_WARN_PCT;
}

void saveClock() {
  lvgl_port_lock(-1);
  const uint32_t seconds = ui::clockSeconds();
  lvgl_port_unlock();
  gPrefs.putUInt("clock", seconds);
}

void saveOdometer() {
  lvgl_port_lock(-1);
  const float km = gOdometerKm;
  lvgl_port_unlock();
  gPrefs.putFloat("odo", km);
}

void handleSerial() {
  while (Serial.available() > 0) {
    const char c = (char)Serial.read();
    if (c == '\n' || c == '\r') {
      if (gSerialLine.startsWith("time ")) {
        int h = 0;
        int m = 0;
        int s = 0;
        const int n = sscanf(gSerialLine.c_str() + 5, "%d:%d:%d", &h, &m, &s);
        if (n >= 2 && h >= 0 && h < 24 && m >= 0 && m < 60 && s >= 0 && s < 60) {
          lvgl_port_lock(-1);
          ui::setClock(h, m, s);
          lvgl_port_unlock();
          Serial.printf("Clock set to %02d:%02d:%02d\n", h, m, s);
        } else {
          Serial.println("Usage: time HH:MM[:SS]");
        }
      } else if (gSerialLine == "time") {
        lvgl_port_lock(-1);
        const uint32_t seconds = ui::clockSeconds();
        lvgl_port_unlock();
        Serial.printf("Clock: %02u:%02u:%02u\n", (unsigned)(seconds / 3600U),
                      (unsigned)((seconds / 60U) % 60U), (unsigned)(seconds % 60U));
      } else if (gSerialLine == "demo" || gSerialLine == "demo on" ||
                 gSerialLine == "demo off") {
        if (gSerialLine == "demo") {
          gDemoMode = !gDemoMode;
        } else {
          gDemoMode = gSerialLine == "demo on";
        }
        Serial.printf("Demo mode: %s\n", gDemoMode ? "on" : "off");
      } else if (gSerialLine == "gps") {
        lvgl_port_lock(-1);
        const bool fix = gGps.fixValid();
        const bool speedValid = gGps.speedValid();
        const float speed = gGps.speedKmh();
        const uint32_t sats = gGps.satellites();
        const uint32_t age = gGps.speedAgeMs();
        const uint32_t sentences = gGps.sentences();
        const uint32_t crc = gGps.checksumErrors();
        const uint32_t chars = gGps.charsProcessed();
        lvgl_port_unlock();
        Serial.printf(
            "GPS: fix=%d speed=%.1f km/h valid=%d age=%lu ms sats=%lu "
            "fixSentences=%lu crcErrors=%lu chars=%lu\n",
            fix ? 1 : 0, speed, speedValid ? 1 : 0, (unsigned long)age,
            (unsigned long)sats, (unsigned long)sentences, (unsigned long)crc,
            (unsigned long)chars);
      } else if (gSerialLine == "io") {
        lvgl_port_lock(-1);
        const bool present = gIoPresent;
        const uint16_t io = gIo.lastInputs();
        lvgl_port_unlock();
        Serial.printf("AW9523B: %s at 0x%02X, inputs=0x%04X\n",
                      present ? "found" : "not found", gIo.address(), io);
        if (present) {
          Serial.printf(
              "  oil=%d charge=%d high=%d low=%d turnL=%d turnR=%d glow=%d "
              "ign=%d park=%d brakeFault=%d\n",
              (io & (1u << 0)) == 0, (io & (1u << 1)) == 0,
              (io & (1u << 2)) == 0, (io & (1u << 3)) == 0,
              (io & (1u << 4)) == 0, (io & (1u << 5)) == 0,
              (io & (1u << 6)) == 0, (io & (1u << 7)) == 0,
              (io & (1u << 8)) == 0, (io & (1u << 10)) == 0);
        }
      } else if (gSerialLine == "adc") {
        lvgl_port_lock(-1);
        const bool present = gAdcPresent;
        const uint8_t address = gAdc.address();
        float volts[Ads1115::kChannelCount];
        bool ok[Ads1115::kChannelCount];
        for (uint8_t i = 0; i < Ads1115::kChannelCount; ++i) {
          volts[i] = gAdcVolts[i];
          ok[i] = gAdcReadOk[i];
        }
        const float batteryV = gAdcBatteryV;
        const bool batteryValid = gAdcBatteryValid;
        const float coolantC = gAdcCoolantC;
        const bool coolantValid = gAdcCoolantValid;
        const float fuelPct = gAdcFuelPct;
        const bool fuelValid = gAdcFuelValid;
        const float rpm = gAdcRpm;
        const bool rpmValid = gAdcRpmValid;
        lvgl_port_unlock();
        Serial.printf("ADS1115: %s at 0x%02X\n",
                      present ? "found" : "not found", address);
        if (present) {
          Serial.printf(
              "  A0=%.4fV A1=%.4fV A2=%.4fV A3=%.4fV ok=%d%d%d%d\n",
              volts[0], volts[1], volts[2], volts[3], ok[0], ok[1], ok[2],
              ok[3]);
          Serial.printf(
              "  battery=%.1fV(%d) coolant=%.1fC(%d) fuel=%.0f%%(%d) "
              "rpm=%.0f(%d)\n",
              batteryV, batteryValid, coolantC, coolantValid, fuelPct,
              fuelValid, rpm, rpmValid);
        }
      }
      gSerialLine = "";
    } else if (gSerialLine.length() < 32) {
      gSerialLine += c;
    }
  }
}

void updateCb(lv_timer_t* /*timer*/) {
  const uint32_t now = millis();
  float dt = gLastUpdateMs == 0 ? 0.05f : (now - gLastUpdateMs) / 1000.0f;
  gLastUpdateMs = now;
  if (dt < 0.0f || dt > 1.0f) {
    dt = 0.05f;
  }
  gDemoTime += dt;

  Values v = demo::make(gDemoTime);
  if (!gDemoMode) {
    gGps.poll();
    v.speedKmh = gGps.speedKmh();
    v.speedValid = gGps.speedValid();
    if (v.speedValid) {
      gOdometerKm += v.speedKmh * dt / 3600.0f;
    }
    v.odometerKm = gOdometerKm;

    if (gAdcPresent) {
      pollAdc(now);
      applyAdcValues(v);
    }

    if (gIoPresent) {
      uint16_t io = 0;
      const bool ioOk = gIo.readInputs(io);
      if (ioOk) {
        applyIoInputs(v, io);
      }
      // Oil-pressure alarm beeps like the legacy dashboard.
      if (ioOk && v.oilWarning) {
        if (now - gLastBeepMs >= 250) {
          gLastBeepMs = now;
          gBuzzerOn = !gBuzzerOn;
          gIo.setBuzzer(gBuzzerOn);
        }
      } else if (gBuzzerOn) {
        gBuzzerOn = false;
        gIo.setBuzzer(false);
      }
    }
  } else if (gBuzzerOn) {
    gBuzzerOn = false;
    gIo.setBuzzer(false);
  }
  ui::update(v);
}

bool readIgnitionOn() {
  if (!gIoPresent) {
    return true;
  }
  uint16_t io = 0;
  if (!gIo.readInputs(io)) {
    return false;
  }
  return (io & (1u << 7)) == 0;
}

void setLcdReset(bool high) {
  if (gBoard == nullptr) {
    return;
  }
  auto expander = gBoard->getIO_Expander();
  if (expander == nullptr) {
    return;
  }
  auto base = expander->getBase();
  if (base == nullptr) {
    return;
  }
  base->digitalWrite(LCD_RST_EXPANDER_PIN, high ? 1 : 0);
}

void resetLcdPanel() {
  setLcdReset(false);
  vTaskDelay(pdMS_TO_TICKS(10));
  setLcdReset(true);
  vTaskDelay(pdMS_TO_TICKS(100));
}

void enterSleep() {
  if (gDemoMode || !gIoPresent || readIgnitionOn()) {
    return;
  }

  Serial.println("Sleep: ignition off, backlight off, light sleep polling");
  if (gBacklight != nullptr) {
    gBacklight->off();
  }
  if (!lvgl_port_suspend()) {
    if (gBacklight != nullptr) {
      gBacklight->on();
    }
    return;
  }
  auto lcd = gBoard != nullptr ? gBoard->getLCD() : nullptr;
  if (lcd != nullptr && !lcd->del()) {
    Serial.println("Sleep: LCD del failed");
  }
  setLcdReset(false);
  gSleeping = true;

  while (!readIgnitionOn()) {
    esp_sleep_enable_timer_wakeup(SLEEP_POLL_US);
    const esp_err_t err = esp_light_sleep_start();
    if (err != ESP_OK) {
      delay(SLEEP_POLL_MS);
    }
  }

  Serial.println("Wake: ignition on, restoring display");
  resetLcdPanel();
  if (lcd != nullptr && !lcd->begin()) {
    Serial.println("Wake: LCD begin failed");
  }

  lvgl_port_lock(-1);
  lvgl_port_sync_tick();
  updateCb(nullptr);
  lv_obj_invalidate(lv_scr_act());
  lv_refr_now(nullptr);
  lvgl_port_resume();
  lvgl_port_unlock();

  if (gBacklight != nullptr) {
    gBacklight->on();
  }
  gLastUpdateMs = millis();
  gSleeping = false;
  Serial.println("Display on");
}

}  // namespace

void setup() {
  Serial.begin(115200);
#if defined(ARDUINO_USB_CDC_ON_BOOT) && ARDUINO_USB_CDC_ON_BOOT
  Serial.setTxTimeoutMs(0);  // never block the dashboard on a missing USB host
#endif
  Serial.printf("VW T3 dashboard v%s: Waveshare ESP32-S3-Touch-LCD-7\n", T3DASH_VERSION);

  gGps.begin(GPS_RX_PIN, GPS_TX_PIN, GPS_BAUD, GPS_HOLD_MS);

  gBoard = new Board();
  Board* board = gBoard;
  board->init();

  auto lcd = board->getLCD();
#if LVGL_PORT_AVOID_TEARING_MODE
  lcd->configFrameBufferNumber(LVGL_PORT_DISP_BUFFER_NUM);
#endif
#if ESP_PANEL_DRIVERS_BUS_ENABLE_RGB && CONFIG_IDF_TARGET_ESP32S3
  auto lcd_bus = lcd->getBus();
  if (lcd_bus->getBasicAttributes().type == ESP_PANEL_BUS_TYPE_RGB) {
    static_cast<BusRGB*>(lcd_bus)->configRGB_BounceBufferSize(lcd->getFrameWidth() * 20);
  }
#endif
  assert(board->begin());
  gBacklight = board->getBacklight();
  if (gBacklight != nullptr) {
    gBacklight->on();
  }

  gIoPresent = gIo.begin();
  Serial.printf("AW9523B: %s at 0x%02X\n",
                gIoPresent ? "found" : "not found", gIo.address());
  gAdcPresent = gAdc.begin();
  Serial.printf("ADS1115: %s at 0x%02X\n",
                gAdcPresent ? "found" : "not found", gAdc.address());

  Serial.println("Initializing LVGL");
  lvgl_port_init(board->getLCD(), board->getTouch());

  Serial.println("Creating UI");
  lvgl_port_lock(-1);
  ui::init();
  lv_timer_create(updateCb, INPUT_UPDATE_MS, nullptr);
  lvgl_port_unlock();

  gPrefs.begin("t3dash", false);
  gOdometerKm = gPrefs.getFloat("odo", 0.0f);
  const uint32_t savedClock = gPrefs.getUInt("clock", 0xFFFFFFFFU);
  if (savedClock != 0xFFFFFFFFU) {
    lvgl_port_lock(-1);
    ui::setClock((int)(savedClock / 3600U), (int)((savedClock / 60U) % 60U),
                 (int)(savedClock % 60U));
    lvgl_port_unlock();
  }
  lvgl_port_lock(-1);
  ui::consumeClockChanged();
  lvgl_port_unlock();

  gLastClockSaveMs = millis();
  Serial.printf("Odometer: %.1f km\n", gOdometerKm);
  Serial.println("Speed: NEO-6M GPS on UART2 (GPIO44 RX / GPIO43 TX, 9600)");
  Serial.println("Commands: 'gps' status, 'io' inputs, 'adc' sensors, 'demo [on|off]' bench mode, 'time HH:MM[:SS]'");
}

void loop() {
  handleSerial();

  if (!gSleeping) {
    lvgl_port_lock(-1);
    const bool clockChanged = ui::consumeClockChanged();
    const bool readyForSleep = ui::sleepReady();
    lvgl_port_unlock();
    if (clockChanged) {
      saveClock();
    }

    const uint32_t now = millis();
    if (now - gLastClockSaveMs >= CLOCK_SAVE_MS) {
      gLastClockSaveMs = now;
      saveClock();
      saveOdometer();
    }

    if (readyForSleep && gIoPresent && !gDemoMode) {
      saveClock();
      saveOdometer();
      gLastClockSaveMs = millis();
      enterSleep();
    }
  }
  delay(20);
}
