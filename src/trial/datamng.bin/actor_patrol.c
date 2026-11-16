#include "actor_ai.h"

extern unsigned short TrialMissionFlags;
extern short TrialEscortState;

short ThinkActorPatrol(void)
{
    short input = 0;
    int x, z, distance;

    x = PlayerActor->position->vx - CurrentActor->position->vx;
    z = PlayerActor->position->vz - CurrentActor->position->vz;
    distance = SquareRoot0(x * x + z * z);
    if (CurrentActor->kind == 0x11 ||
        (CurrentActor->kind == 0x10 && (TrialMissionFlags & 0xf) == 4))
    {
        if (CurrentActor->kind == 0x10 && TrialEscortState == 2)
        {
            CurrentActor->thinking.target_angle =
                GetDirection(x, z, CurrentActor->rotation->vy);
            if (CurrentActorThinking->target_angle > 300)
                input = 0x20;
            else if (CurrentActorThinking->target_angle < -300)
                input = 0x80;
            return input;
        }
        if (ActorAlertTimer)
        {
            if (CurrentActor->kind == 0x11)
                return input;
            if (!(GameTick % 30))
            {
                if (CurrentActor->pad.buttons & 0xa0)
                    input = 0;
                else
                {
                    input = 0x20;
                    if (rand() & 1)
                        input = 0x80;
                }
            }
            else if (CurrentActor->pad.buttons & 0xa0)
                input = CurrentActor->pad.buttons;
            return input;
        }
        if (__builtin_abs(x) > 8000 || __builtin_abs(z) > 8000)
        {
            if (CurrentActor->kind == 0x11)
            {
                if (!(GameTick % 120))
                    PlayActorVoice(CurrentActor, 8);
            }
            else
                input = GetActorMovementInput(
                    PlayerActor->position->vx - CurrentActorPosition->vx,
                    PlayerActor->position->vz - CurrentActorPosition->vz) & 0xa0;
            return input;
        }
        if (CurrentActor->kind == 0x11 && distance > 750)
        {
            input = GetActorMovementInput(x, z);
            if ((input & 0x10) &&
                __builtin_abs(CurrentActorThinking->floor_heights[ACTOR_AHEAD]) > 5000 &&
                CurrentActorThinking->floor_heights[ACTOR_AHEAD] != 0x80000000)
                input &= ~0x10;
            return input;
        }
    }
    if (!CurrentActorThinking->forced_input)
    {
        if ((CurrentActor->flags & 0x40) && CurrentActor->health > 0)
            ChangeCurrentActorAction(0x701, 1);
        input = GetActorPatrolInput(CurrentActor);
    }
    return input;
}
