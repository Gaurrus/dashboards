# GPS Speed (u-blox NEO-6M) — Design

Date: 2026-11-30
Status: approved (user chose "hold 3 s, then `--`" for a lost fix)

## Intent

The speedometer will take vehicle speed from a u-blox NEO-6M receiver instead
of the ABS pulse input. The firmware, connection diagram and electrical
schematic must reflect that.

## Goals

- Real GPS speed on the Waveshare dashboard.
- Odometer accumulated from GPS speed and persisted across reboots.
- Clear wiring documentation: NEO-6M on the UART2 header.
- No false 0 km/h when the receiver has no fix.

## Non-goals

- Wiring real RPM/temp/fuel/battery/MCP23017 inputs in this step.
- Automatic clock sync from GPS UTC.
- Keeping ABS speed as an active fallback.

## Decisions

- **Pins:** board UART2 header, `TX(GPS)→GPIO44`, `RX(GPS)←GPIO43`, 9600 8N1.
  The board slide switch must select the UART2 header, not CH343.
- **Logs:** `ARDUINO_USB_CDC_ON_BOOT=1`; `Serial` moves to native USB. Upload
  either via native USB or by switching back to the CH343 position.
- **Parser:** TinyGPSPlus on `HardwareSerial(1)`, shared module
  `include/gps_speed.h` + `src/hal/gps_speed.cpp`.
- **Validity:** speed is valid only when `location.isValid()` and
  `speed.age() <= 3000 ms`. This holds the last speed for 3 s after the last
  sentence, then the UI shows `--`.
- **Odometer:** integrate valid speed in the UI tick and store `odo` in the
  `t3dash` NVS namespace every 10 min together with the clock.
- **Demo:** other gauges remain from `demo::make()`. Serial `demo [on|off]`
  switches the whole dashboard back to demo for bench tests; `gps` prints
  diagnostics.
- **Version:** 1.4.0.

## Consequences

- The CH343 "UART" USB-C port cannot be used while GPS is connected.
- GPS needs sky view; cold start can show `--` for tens of seconds.
- Odometer starts at 0 on the first run with this firmware (no stored value).
