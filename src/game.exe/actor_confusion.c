#include "actor_ai.h"

/* This callback reuses pause_ticks as a state, not a countdown. phase records
 * whether the state's initial input has already been issued. */
enum ConfusionStep {
    CONFUSION_ATTACK_RIGHT,
    CONFUSION_BACK_AWAY,
    CONFUSION_ATTACK_LEFT
};

enum { CONFUSION_BACK_AWAY_TICKS = 30 };

short ThinkActorConfusion(void)
{
    int category = (CurrentActor->weapon->kind & WEAPON_CATEGORY_MASK) >> WEAPON_CATEGORY_SHIFT;
    short input;

    if (CurrentActor->state == ACTOR_STATE_ATTACK)
        return GetActorComboInput(0x7fffffff, 2047);
    if (CurrentActorThinking->phase)
    {
        input = CurrentActor->pad.buttons;
        if (CurrentActorThinking->pause_ticks == CONFUSION_ATTACK_RIGHT)
        {
            CurrentActorThinking->pause_ticks = CONFUSION_BACK_AWAY;
            CurrentActorThinking->phase = 0;
        }
        else if (CurrentActorThinking->pause_ticks == CONFUSION_BACK_AWAY)
        {
            if (!--CurrentActorThinking->input_ticks)
            {
                CurrentActorThinking->pause_ticks = CONFUSION_ATTACK_LEFT;
                CurrentActorThinking->phase = 0;
            }
        }
        else
        {
            CurrentActorThinking->pause_ticks = CONFUSION_ATTACK_RIGHT;
            CurrentActorThinking->phase = 0;
        }
    }
    else
    {
        if (CurrentActorThinking->pause_ticks == CONFUSION_ATTACK_RIGHT)
        {
            input = (PAD_ATTACK | PAD_RIGHT);
            if (category == WEAPON_CATEGORY_RANGED)
                input = PAD_ATTACK;
        }
        else if (CurrentActorThinking->pause_ticks == CONFUSION_BACK_AWAY)
        {
            input = (PAD_RIGHT | PAD_DOWN);
            CurrentActorThinking->input_ticks = CONFUSION_BACK_AWAY_TICKS;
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
