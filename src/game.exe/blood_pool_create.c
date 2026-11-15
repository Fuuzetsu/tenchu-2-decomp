#include "effect.h"

SurfaceEffect *CreateBloodPool(void)
{
    Effect *effect = AllocateEffect();
    SurfaceEffect *pool = (SurfaceEffect *)effect->data;

    effect->priority = 9;
    effect->handler = 10;
    RegisterEffect(effect);
    return pool;
}
