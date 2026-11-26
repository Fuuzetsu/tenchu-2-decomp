#include "actor_ai.h"

void ResetAllPlacedActors(void)
{
    Actor *actor;
    int i;

    for (i = 0; i < 40; i++) {
        actor = ResetPlacedActor(i, 0);
        if (actor)
            actor->flags &= ~ACTOR_AI_ENABLED;
    }
}
