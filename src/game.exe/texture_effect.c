#include "texture_effect.h"

void DrawEmptyEffect(Effect *effect)
{
}

TextureAnimationEffect *CreateTextureAnimationEffect(void)
{
    Effect *effect = AllocateEffect();
    TextureAnimationEffect *animation;
    effect->kind = EFFECT_KIND_TEXTURE_ANIMATION;
    effect->handler = EFFECT_HANDLER_TEXTURE_ANIMATION;
    animation = (TextureAnimationEffect *)effect->data;
    RegisterEffect(effect);
    return animation;
}

TextureScrollEffect *CreateTextureScrollEffect(void)
{
    Effect *effect = AllocateEffect();
    TextureScrollEffect *scroll;
    effect->kind = EFFECT_KIND_TEXTURE_SCROLL;
    effect->handler = EFFECT_HANDLER_TEXTURE_SCROLL_INIT;
    scroll = (TextureScrollEffect *)effect->data;
    RegisterEffect(effect);
    return scroll;
}

void RemoveTextureEffects(void)
{
    Effect *current = &EffectList;
    Effect *previous;

    /* Advancing through removed nodes retains the retail adjacent-node bug. */
    while (previous = current, current = current->next) {
        if (current->kind == EFFECT_KIND_TEXTURE_ANIMATION ||
            current->kind == EFFECT_KIND_TEXTURE_SCROLL) {
            previous->next = current->next;
            *--EffectFreeCursor = current;
        }
    }
}
