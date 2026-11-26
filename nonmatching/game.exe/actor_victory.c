#include "actor_ai.h"

/* Retail uses a 32-byte frame; this draft uses 24. The remaining code matches. */

int rand(void);

short ThinkActorVictory(void)
{
    if (CurrentActor->health > 0)
    {
        if (CurrentActorThinking->behavior != 100)
        {
            CurrentActorThinking->input_ticks = CurrentActorThinking->pause_ticks = 0;
            CurrentActorThinking->behavior = 100;
            CurrentActorThinking->phase = 0;
            CurrentActorThinking->input_ticks = rand() % 50 + 10;
        }
        else if (CurrentActorThinking->phase == 0)
        {
            if (--CurrentActorThinking->input_ticks)
                return 0;
            CurrentActorThinking->phase = 1;
        }
        else if (CurrentActorThinking->phase == 1)
        {
            if ((int)(CurrentActor->flags & ACTOR_AWARENESS_MASK) > ACTOR_AWARENESS_SUSPICIOUS)
                ChangeCurrentActorAction(0x70d, 1);
            CurrentActorThinking->phase = 2;
        }
        else if (CurrentActorThinking->phase == 2)
        {
            if (CurrentActor->state == ACTOR_STATE_TRANSITION)
                return 0;
            if (CurrentActor->flags & ACTOR_WEAPON_DRAWN)
            {
                ChangeCurrentActorAction(0x701, 1);
                CurrentActorThinking->phase = 3;
            }
        }
    }
    return 0;
}
