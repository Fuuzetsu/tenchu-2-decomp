#include "effect.h"

SurfaceEffect *CreateBloodPool(void)
{
    Effect *effect = AllocateEffect();
    SurfaceEffect *pool = (SurfaceEffect *)effect->data;

    effect->kind = EFFECT_KIND_BLOOD_POOL;
    effect->handler = EFFECT_HANDLER_BLOOD_POOL;
    RegisterEffect(effect);
    return pool;
}
