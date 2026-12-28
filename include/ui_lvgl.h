#pragma once

#include <stdint.h>

#include "dash_types.h"

// LVGL 8.4 dashboard, designed for 800x480.
// init() requires lv_init() to have been called already.
namespace ui {

void init();
void update(const Values& v);
void skipBoot();

// True once the ignition-off goodbye screen has faded to black, so the
// firmware can turn the backlight off and enter sleep.
bool sleepReady();

// Screen brightness in percent (0..100). Implemented as a black overlay so it
// works on panels whose backlight is switch-only (Waveshare 7").
void setBrightness(int percent);
int brightness();

// Independent internal clock (time of day, no external RTC/NTP required).
// The clock keeps running from the UI tick; call setClock() to set it.
void setClock(int hour, int minute, int second = 0);
uint32_t clockSeconds();
bool consumeClockChanged();

namespace internal {

// Shared speed accent color used by the classic gauge and the compact layout.
// The ARC COLOR menu is owned by the classic layout.
uint32_t speedColor();
void showSpeedColorMenu();

}  // namespace internal

}  // namespace ui
