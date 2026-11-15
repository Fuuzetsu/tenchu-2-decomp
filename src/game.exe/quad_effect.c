#include "effect.h"

QuadEffect *CreateQuadEffect(void)
{
    Effect *effect = AllocateEffect();
    QuadEffect *quads;
    effect->priority = 11;
    effect->handler = 12;
    quads = (QuadEffect *)effect->data;
    quads->count = 1;
    quads->parent = 0;
    quads->motion = 0;
    RegisterEffect(effect);
    return quads;
}
