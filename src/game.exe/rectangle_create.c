#include "effect.h"

PointEffect *CreateRectangleEffect(void)
{
    Effect *effect = AllocateEffect();
    PointEffect *points = (PointEffect *)effect->data;

    effect->kind = EFFECT_KIND_RECTANGLE;
    effect->handler = EFFECT_HANDLER_RECTANGLE;
    RegisterEffect(effect);
    return points;
}
