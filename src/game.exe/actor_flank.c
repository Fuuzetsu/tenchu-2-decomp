#include "actor_ai.h"

int rand(void);
int abs(int value);

short ThinkActorFlank(void)
{
    short input = 0;

    if (CurrentActorThinking->target_distance < 10000 && ActorVisibility != -2)
        ActorVisibility = 0;
    if (CurrentActor->state == 8)
        return input;
    if (CurrentActor->state == 9)
    {
        CurrentActorThinking->chase_offset.vx = 0;
        CurrentActorThinking->chase_offset.vy = 0;
        CurrentActorThinking->chase_offset.vz = 0;
        CurrentActorThinking->behavior = 0;
        return GetActorComboInput(3000, 1300);
    }
    if (!CurrentActorThinking->behavior)
    {
        if (CurrentActorThinking->target_distance < 4000)
        {
            input = 0x10;
            if (ActorFacingAngle < 512)
            {
                input = CurrentActorThinking->target_angle > 0 ? 0x80 : 0x20;
                if (CurrentActorThinking->target_distance < 2000 && CurrentActor->target->state == 9)
                {
                    if ((rand() & 255) < ActorCombatProbabilities[GameDifficulty])
                        input |= 0x40;
                }
            }
            if ((CurrentActor->flags & 0x8000) || abs(CurrentActorThinking->player_angle) > 1024)
                CurrentActorThinking->behavior = 1;
        }
        else
            CurrentActorThinking->behavior = 1;
    }
    else
    {
        input = ActorCombatPrograms[CurrentActor->weapon->kind >> 12]();
        if (!(input & 0x8000))
        {
            if (CurrentActor->state != 9)
                CurrentActorThinking->input_ticks += CurrentActorThinking->input_ticks != 255;
        }
        else
            CurrentActorThinking->input_ticks = 0;
    }
    if (CurrentActor->pad.buttons & 0x8000)
        input &= 0x7fff;
    return input;
}
