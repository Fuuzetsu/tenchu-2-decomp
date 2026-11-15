#include "effect.h"

SpriteEffect *CreateSpriteEffect(void)
{
    Effect *effect = AllocateEffect();
    SpriteEffect *sprites = (SpriteEffect *)effect->data;

    effect->priority = 6;
    effect->handler = 7;
    sprites->count = 1;
    sprites->parent = 0;
    sprites->motion = 0;
    RegisterEffect(effect);
    return sprites;
}
