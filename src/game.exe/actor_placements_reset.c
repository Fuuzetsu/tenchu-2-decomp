#include "actor_ai.h"

void ResetAllPlacedActors(void)
{
    Actor *actor;
    int i;

    for (i = 0; i < ACTOR_PLACEMENT_COUNT; i++) {
        actor = ResetPlacedActor(i, 0);
        if (actor)
            actor->flags &= ~ACTOR_AI_ENABLED;
    }
}
