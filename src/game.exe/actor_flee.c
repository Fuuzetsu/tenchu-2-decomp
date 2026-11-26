#include "actor_ai.h"

short ThinkActorFlee(void)
{
    short input = 0;

    if (CurrentActorThinking->forced_input)
        return 0;
    CurrentActorThinking->decision_code = 0;
    if (CurrentActorThinking->target_distance < 15000 && ActorVisibility != -2)
    {
        ActorVisibility = 0;
        CurrentActorThinking->decision_code = 2;
    }
    if (CurrentActorThinking->target_angle > 0)
    {
        input = 0x80;
        CurrentActorThinking->decision_code = 4;
    }
    else if (CurrentActorThinking->target_angle < 0)
    {
        input = 0x20;
        CurrentActorThinking->decision_code = 5;
    }
    if (ActorFacingAngle < 1000)
    {
        input |= 0x40;
        CurrentActorThinking->decision_code = 7;
    }
    else
    {
        input |= 0x10;
        CurrentActorThinking->decision_code = 8;
    }
    if ((CurrentActor->flags & ACTOR_TERRAIN_BLOCKED) && ActorFacingAngle > 1000 &&
        !CurrentActorThinking->forced_input)
    {
        CurrentActorThinking->forced_input = (1024 / CurrentActor->turn) |
            (CurrentActorThinking->target_angle > 0 ? 0x800000 : 0x200000);
        CurrentActorThinking->decision_code = 20;
    }
    return input;
}
