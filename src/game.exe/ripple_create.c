#include "effect.h"

SurfaceEffect *CreateWaterRipple(void)
{
    Effect *effect = AllocateEffect();
    SurfaceEffect *ripple = (SurfaceEffect *)effect->data;

    effect->priority = 12;
    effect->handler = 13;
    RegisterEffect(effect);
    return ripple;
}
