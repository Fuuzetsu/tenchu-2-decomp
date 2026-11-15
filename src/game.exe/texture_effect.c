#include "texture_effect.h"

void DrawEmptyEffect(Effect *effect)
{
}

TextureAnimationEffect *CreateTextureAnimationEffect(void)
{
    Effect *effect = AllocateEffect();
    TextureAnimationEffect *animation;
    effect->priority = 1;
    effect->handler = 4;
    animation = (TextureAnimationEffect *)effect->data;
    RegisterEffect(effect);
    return animation;
}

TextureScrollEffect *CreateTextureScrollEffect(void)
{
    Effect *effect = AllocateEffect();
    TextureScrollEffect *scroll;
    effect->priority = 2;
    effect->handler = 5;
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
        if (current->priority == 1 || current->priority == 2) {
            previous->next = current->next;
            *--EffectFreeCursor = current;
        }
    }
}
