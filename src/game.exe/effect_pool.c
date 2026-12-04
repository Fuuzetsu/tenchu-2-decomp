#include "effect.h"

void *memset(void *target, int value, unsigned int bytes);

void ResetEffects(void)
{
    int i;
    for (i = 0; i < EFFECT_SLOT_COUNT; i++)
    {
        EffectStorage[i].handler = EFFECT_HANDLER_UNASSIGNED;
        EffectFreeSlots[i] = &EffectStorage[i];
    }
    EffectList.next = 0;
    EffectFreeCursor = EffectFreeSlots;
    WeatherEnabled = 0;
    WeatherAfterUpdate = 0;
}

Effect *AllocateEffect(void)
{
    Effect *effect;

    if (EffectFreeCursor < EffectFreeSlots + EFFECT_RECLAIM_AT)
        effect = *EffectFreeCursor++;
    else
    {
        effect = EffectList.next;
        /* Reclaim the first disposable kind in insertion order. */
        while (effect->kind < EFFECT_KIND_FIRST_RECLAIMABLE)
            effect = effect->next;
        RemoveEffect(effect);
        effect = AllocateEffect();
    }
    memset(effect, 0, sizeof(Effect));
    return effect;
}

void RegisterEffect(Effect *effect)
{
    Effect *last = &EffectList;

    while (last->next != 0)
        last = last->next;
    effect->next = 0;
    last->next = effect;
}

void RemoveEffect(Effect *effect)
{
    Effect *current = &EffectList;
    Effect *previous;

    while (previous = current, current = current->next)
    {
        if (current == effect)
        {
            previous->next = current->next;
            *--EffectFreeCursor = current;
            return;
        }
    }
}
