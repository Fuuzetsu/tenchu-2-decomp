#include "actor_ai.h"

int rand(void);

short ThinkActorLookAround(void)
{
    short input = 0;

    if (CurrentActor->motion.action == ACTOR_ACTION_IDLE_GESTURE)
        return 0;
    if (CurrentActorThinking->input_ticks)
    {
        input = CurrentActor->pad.buttons;
        CurrentActorThinking->input_ticks--;
    }
    else if (!CurrentActorThinking->phase)
    {
        input = PAD_LEFT;
        if (rand() & 1)
            input = PAD_RIGHT;
        CurrentActorThinking->input_ticks = 1024 / CurrentActor->turn + 1;
        CurrentActorThinking->pause_ticks = rand() % 21 + 180;
        CurrentActorThinking->phase = 1;
    }
    else
    {
        if (!--CurrentActorThinking->pause_ticks)
            CurrentActorThinking->phase = 0;
        else if (CurrentActorThinking->pause_ticks == 92 && CurrentActor->health > 0 &&
                 !(rand() & 31))
            ChangeCurrentActorAction(ACTOR_ACTION_IDLE_GESTURE, 1);
    }
    return input;
}
