#include "actor_ai.h"

short ThinkActorConfusion(void)
{
    int category = (CurrentActor->weapon->kind & 0xf000) >> 12;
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
            input = 0x8020;
            if (category == 4)
                input = 0x8000;
        }
        else if (CurrentActorThinking->pause_ticks == 1)
        {
            input = 0x60;
            CurrentActorThinking->input_ticks = 30;
        }
        else
        {
            input = 0x8080;
            if (category == 4)
                input = 0x8000;
        }
        CurrentActorThinking->phase = 1;
    }
    if (CurrentActor->pad.buttons & 0x8000)
        input &= 0x7fff;
    return input;
}
