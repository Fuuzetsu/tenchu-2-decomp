#include "effect.h"

PointEffect *CreateRectangleEffect(void)
{
    Effect *effect = AllocateEffect();
    PointEffect *points = (PointEffect *)effect->data;

    effect->priority = 5;
    effect->handler = 2;
    RegisterEffect(effect);
    return points;
}
