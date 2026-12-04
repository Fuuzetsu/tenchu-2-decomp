#include "effect.h"

SurfaceEffect *CreateWaterRipple(void)
{
    Effect *effect = AllocateEffect();
    SurfaceEffect *ripple = (SurfaceEffect *)effect->data;

    effect->kind = EFFECT_KIND_WATER_RIPPLE;
    effect->handler = EFFECT_HANDLER_WATER_RIPPLE;
    RegisterEffect(effect);
    return ripple;
}
