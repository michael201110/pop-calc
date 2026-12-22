#pragma once
#include <stdbool.h>
#include "esp_err.h"

#ifdef __cplusplus
extern "C" {
#endif
// One capture per boot on a stationary, independently verified camera. The
// motor must be disconnected and the DSI PHY must not own the shared LDO.
esp_err_t popcalc_csi_prepare(void);
esp_err_t popcalc_csi_capture_once(int clock_mhz, bool pattern);
#ifdef __cplusplus
}
#endif
