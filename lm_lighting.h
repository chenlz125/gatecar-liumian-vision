/* C adapter for the copied Liumian lighting model. GPL-3.0. */
#ifndef LM_LIGHTING_H
#define LM_LIGHTING_H
#include "code/lm_port.h"
void LM_LightingInit(void);
void LM_LightingApply(uint8 *pixels);
#endif
