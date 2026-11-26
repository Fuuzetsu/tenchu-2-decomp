#include "actor_ai.h"

short ThinkActorInvestigate(void)
{
    short input = 0;

    if ((ActorThinkingFlags & ACTOR_TERRAIN_BLOCKED) && !CurrentActorThinking->forced_input)
        CurrentActorThinking->forced_input = (512 / CurrentActor->turn + 1) |
            (CurrentActorThinking->target_angle > 0 ? (PAD_RIGHT << 16) : (PAD_LEFT << 16));
    if (CurrentActorThinking->visibility < 0)
        input = GetActorMovementInput(CurrentActor->destination.vx - CurrentActorPosition->vx,
                                      CurrentActor->destination.vz - CurrentActorPosition->vz);
    else if (CurrentActorThinking->visibility > 0)
        input = GetActorMovementInput(0, 0);
    return input;
}
