#include "effect.h"

PointEffect *CreatePointEffect(void)
{
    Effect *effect = AllocateEffect();
    PointEffect *points = (PointEffect *)effect->data;

    effect->kind = EFFECT_KIND_POINT;
    effect->handler = EFFECT_HANDLER_POINT;
    RegisterEffect(effect);
    return points;
}
