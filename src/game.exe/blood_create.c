#include "effect.h"

SurfaceEffect *CreateBloodEffect(void)
{
    Effect *effect = AllocateEffect();
    SurfaceEffect *blood = (SurfaceEffect *)effect->data;

    effect->kind = EFFECT_KIND_BLOOD;
    effect->handler = EFFECT_HANDLER_BLOOD;
    RegisterEffect(effect);
    return blood;
}
