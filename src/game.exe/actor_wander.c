#include "actor_ai.h"

int rand(void);
int abs(int value);

short ThinkActorWander(void)
{
    short input = 0;
    int x, z;

    if (CurrentActorThinking->forced_input || CurrentActor->motion.action == ACTOR_ACTION_IDLE_GESTURE)
        return 0;
    CurrentActorThinking->decision_code = 0;
    if (!CurrentActorThinking->phase)
    {
        CurrentActor->destination.vx = CurrentActor->home.vx + rand() % 8000 - 4000;
        CurrentActor->destination.vz = CurrentActor->home.vz + rand() % 8000 - 4000;
        CurrentActor->destination.vy = CurrentActor->home.vy;
        CurrentActorThinking->phase = 1;
        CurrentActorThinking->pause_ticks = 0;
        CurrentActorThinking->decision_code = 10;
    }
    else if (CurrentActorThinking->phase == 1)
    {
        x = CurrentActor->destination.vx - CurrentActorPosition->vx;
        z = CurrentActor->destination.vz - CurrentActorPosition->vz;
        if (abs(x) < 1000 && abs(z) < 1000)
        {
            CurrentActorThinking->input_ticks = 120;
            CurrentActorThinking->phase = 2;
            CurrentActorThinking->decision_code = 20;
        }
        else if (CurrentActor->flags & 0x48000)
        {
            CurrentActorThinking->forced_input = 700 / CurrentActor->turn |
                                                 ((rand() & 1) ? (PAD_RIGHT << 16) : (PAD_LEFT << 16));
            input = 0;
            CurrentActorThinking->input_ticks = 120;
            CurrentActorThinking->phase = 2;
            CurrentActorThinking->decision_code = 21;
        }
        else
        {
            input = GetActorMovementInput(x, z);
            if (((input & PAD_UP) && abs(x) > 4000) || (abs(z) > 4000 && (rand() & 1)))
            {
                if (!(CurrentActor->flags & ACTOR_IN_WATER) &&
                    CurrentActorThinking->floor_heights[ACTOR_AHEAD] != 0x80000000 &&
                    ((CurrentActorThinking->floor_materials[ACTOR_AHEAD] & TERRAIN_CLASS_MASK) ||
                     CurrentActorThinking->floor_heights[ACTOR_AHEAD] > 4000))
                {
                    CurrentActorThinking->forced_input = 700 / CurrentActor->turn |
                                                         ((rand() & 1) ? (PAD_RIGHT << 16) : (PAD_LEFT << 16));
                    input = 0;
                }
            }
            else if (CurrentActorMotion->loop > 3)
            {
                CurrentActorThinking->input_ticks = 15;
                CurrentActorThinking->phase = 2;
            }
            CurrentActorThinking->decision_code = 22;
        }
    }
    else
    {
        if (CurrentActorThinking->pause_ticks)
        {
            CurrentActorThinking->pause_ticks--;
            input = PAD_RIGHT;
        }
        if (!--CurrentActorThinking->input_ticks)
            CurrentActorThinking->phase = 0;
        else if (CurrentActorThinking->input_ticks == 62 && CurrentActor->health > 0 &&
                 !(rand() & 31))
            ChangeCurrentActorAction(ACTOR_ACTION_IDLE_GESTURE, 1);
        CurrentActorThinking->decision_code = 30;
    }
    return input;
}
