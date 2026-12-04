#include "effect.h"

QuadEffect *CreateQuadEffect(void)
{
    Effect *effect = AllocateEffect();
    QuadEffect *quads;
    effect->kind = EFFECT_KIND_QUAD;
    effect->handler = EFFECT_HANDLER_QUAD;
    quads = (QuadEffect *)effect->data;
    quads->count = 1;
    quads->parent = 0;
    quads->motion = 0;
    RegisterEffect(effect);
    return quads;
}
