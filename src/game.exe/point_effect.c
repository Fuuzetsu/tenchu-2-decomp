#include "effect.h"

PointEffect *CreatePointEffect(void)
{
    Effect *effect = AllocateEffect();
    PointEffect *points = (PointEffect *)effect->data;

    effect->priority = 4;
    effect->handler = 1;
    RegisterEffect(effect);
    return points;
}
