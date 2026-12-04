#include "actor_ai.h"

short ThinkActorConfusion(void)
{
    int category = (CurrentActor->weapon->kind & WEAPON_CATEGORY_MASK) >> WEAPON_CATEGORY_SHIFT;
    short input;

    if (CurrentActor->state == ACTOR_STATE_ATTACK)
        return GetActorComboInput(0x7fffffff, 2047);
    if (CurrentActorThinking->phase)
    {
        input = CurrentActor->pad.buttons;
        if (!CurrentActorThinking->pause_ticks)
        {
            CurrentActorThinking->pause_ticks = 1;
            CurrentActorThinking->phase = 0;
        }
        else if (CurrentActorThinking->pause_ticks == 1)
        {
            if (!--CurrentActorThinking->input_ticks)
            {
                CurrentActorThinking->pause_ticks = 2;
                CurrentActorThinking->phase = 0;
            }
        }
        else
        {
            CurrentActorThinking->pause_ticks = 0;
            CurrentActorThinking->phase = 0;
        }
    }
    else
    {
        if (!CurrentActorThinking->pause_ticks)
        {
            input = (PAD_ATTACK | PAD_RIGHT);
            if (category == WEAPON_CATEGORY_RANGED)
                input = PAD_ATTACK;
        }
        else if (CurrentActorThinking->pause_ticks == 1)
        {
            input = (PAD_RIGHT | PAD_DOWN);
            CurrentActorThinking->input_ticks = 30;
        }
        else
        {
            input = (PAD_ATTACK | PAD_LEFT);
            if (category == WEAPON_CATEGORY_RANGED)
                input = PAD_ATTACK;
        }
        CurrentActorThinking->phase = 1;
    }
    if (CurrentActor->pad.buttons & PAD_ATTACK)
        input &= (0xffff & ~PAD_ATTACK);
    return input;
}
