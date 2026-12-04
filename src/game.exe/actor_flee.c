#include "actor_ai.h"

enum { FLEE_SIGHT_HOLD_RANGE = 15000, FLEE_FORWARD_ANGLE = 1000 };

short ThinkActorFlee(void)
{
    short input = 0;

    if (CurrentActorThinking->forced_input)
        return 0;
    CurrentActorThinking->decision_code = 0;
    if (CurrentActorThinking->target_distance < FLEE_SIGHT_HOLD_RANGE && ActorVisibility != ACTOR_SIGHT_LOST)
    {
        ActorVisibility = ACTOR_SIGHT_UNCHANGED;
        CurrentActorThinking->decision_code = 2;
    }
    if (CurrentActorThinking->target_angle > 0)
    {
        input = PAD_LEFT;
        CurrentActorThinking->decision_code = 4;
    }
    else if (CurrentActorThinking->target_angle < 0)
    {
        input = PAD_RIGHT;
        CurrentActorThinking->decision_code = 5;
    }
    if (ActorFacingAngle < FLEE_FORWARD_ANGLE)
    {
        input |= PAD_DOWN;
        CurrentActorThinking->decision_code = 7;
    }
    else
    {
        input |= PAD_UP;
        CurrentActorThinking->decision_code = 8;
    }
    if ((CurrentActor->flags & ACTOR_TERRAIN_BLOCKED) && ActorFacingAngle > FLEE_FORWARD_ANGLE &&
        !CurrentActorThinking->forced_input)
    {
        CurrentActorThinking->forced_input = (1024 / CurrentActor->turn) |
            (CurrentActorThinking->target_angle > 0 ? (PAD_LEFT << 16) : (PAD_RIGHT << 16));
        CurrentActorThinking->decision_code = 20;
    }
    return input;
}
