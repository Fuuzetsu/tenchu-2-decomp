#include "effect.h"

SpriteEffect *CreateSpriteEffect(void)
{
    Effect *effect = AllocateEffect();
    SpriteEffect *sprites = (SpriteEffect *)effect->data;

    effect->kind = EFFECT_KIND_SPRITE;
    effect->handler = EFFECT_HANDLER_SPRITE;
    sprites->count = 1;
    sprites->parent = 0;
    sprites->motion = 0;
    RegisterEffect(effect);
    return sprites;
}
