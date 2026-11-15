#include "effect.h"

SurfaceEffect *CreateBloodEffect(void)
{
    Effect *effect = AllocateEffect();
    SurfaceEffect *blood = (SurfaceEffect *)effect->data;

    effect->priority = 8;
    effect->handler = 9;
    RegisterEffect(effect);
    return blood;
}
