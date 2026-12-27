#pragma once

#include "lvgl.h"

namespace ui {
namespace internal {

void byeInit(lv_obj_t* parent);
bool byeUpdate(bool ignitionOn);
bool byeActive();
bool byeSleepReady();

}  // namespace internal
}  // namespace ui
