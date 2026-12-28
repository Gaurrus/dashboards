#pragma once
#include <Arduino.h>

namespace cfg {

constexpr int PIN_BUZZER = 33;

// ===================== Real board pins =====================
// TFT_eSPI pins are configured through build_flags in platformio.ini:
// CS=15, DC=2, RST=4, MOSI=23, SCK=18, MISO=19, BL=32

// GPIO34..39 are input-only and have no internal pull-ups: add an external 10k to 3.3V.
constexpr int PIN_RPM_IN = 34;  // PC817 collector, active-low pulse
constexpr int PIN_IGNITION = 35;  // PC817 collector, active-low, external 10k to 3.3V

constexpr int PIN_OIL     = 25;
constexpr int PIN_CHARGE  = 26;
constexpr int PIN_BEAM    = 27;
constexpr int PIN_LOW_BEAM = 5;
constexpr int PIN_TURN_L  = 13;
constexpr int PIN_TURN_R  = 14;
constexpr int PIN_GLOW    = 12;  // diesel glow plug indicator (active-low via optocoupler)

// Brake inputs: separate contacts so the UI can tell the parking brake from a
// brake fault (low fluid / failed circuit). Both are make-to-ground switches:
// feed them through PC817 optocouplers (1k/2W + reverse diode), active-low.
// GPIO36/39 are input-only: add an external 10k pull-up to 3.3V.
constexpr int PIN_BRAKE       = 39;  // handbrake switch
constexpr int PIN_BRAKE_FAULT = 36;  // brake fluid level / pressure differential switch

constexpr int I2C_SDA = 21;
constexpr int I2C_SCL = 22;

constexpr int GPS_RX = 16;
constexpr int GPS_TX = 17;
constexpr uint32_t GPS_BAUD = 9600;

// ===================== Gauge ranges =====================
constexpr float SPEED_MAX_KMH = 180.0f;
constexpr float RPM_MAX       = 5500.0f;
constexpr float RPM_REDLINE   = 4500.0f;

constexpr float TEMP_MIN_C  = 40.0f;
constexpr float TEMP_MAX_C  = 130.0f;
constexpr float TEMP_WARN_C = 110.0f;

constexpr float FUEL_MIN_PCT  = 0.0f;
constexpr float FUEL_MAX_PCT  = 100.0f;
constexpr float FUEL_WARN_PCT = 12.0f;

constexpr float BATTERY_MIN_V = 11.0f;
constexpr float BATTERY_MAX_V = 15.0f;

// ===================== Sensor hardware =====================
// Pulses on the coil negative per crank revolution:
// 4-cylinder 4-stroke => 2 ignition events per revolution.
constexpr float RPM_PULSES_PER_REV = 2.0f;

// Reference resistors for the resistive divider measurement.
constexpr float R_REF_TEMP = 2200.0f;   // ohm, pull-up to excitation
constexpr float R_REF_FUEL = 150.0f;    // ohm, pull-up to excitation

// Battery voltage divider (Vnode = Vbat * R_BAT_BOTTOM / (TOP + BOTTOM)).
constexpr float R_BAT_TOP    = 100000.0f;
constexpr float R_BAT_BOTTOM = 22000.0f;

// Excitation rail feeding the resistive coolant/fuel senders (3.3 V).
constexpr float ADC_EXCITATION_V = 3.3f;

// LM2917 frequency-to-voltage output on ADS1115 A3:
// Vout = f_in * Vcc * R1 * C1, with Vcc = 7.56 V (internal zener),
// R1 = 100k, C1 = 3.3 nF.
constexpr float RPM_FV_VOLTS_PER_HZ = 0.0024948f;
// W-terminal frequency per engine RPM: alternator pole pairs * pulley ratio / 60.
// Default: 6 pole pairs * 2.2 pulley ratio / 60 = 0.22 Hz/RPM.
// Verify/calibrate against a known RPM.
constexpr float RPM_FV_HZ_PER_RPM = 0.22f;

// true  -> air-cooled engine, CHT sender curve
// false -> waterboxer, coolant NTC curve
constexpr bool TEMP_USE_CHT = false;

// ===================== Display =====================
constexpr int SCREEN_W = 320;
constexpr int SCREEN_H = 240;

// ===================== Filter time constants, seconds =====================
constexpr float TAU_FAST = 0.12f;
constexpr float TAU_SLOW = 0.60f;

}  // namespace cfg
