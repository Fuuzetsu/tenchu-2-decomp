#include "actor_ai.h"

void RestartAllPlacedActors(void)
{
    Actor *actor;
    int i;

    for (i = 0; i < ACTOR_PLACEMENT_COUNT; i++) {
        actor = ResetPlacedActor(i, 1);
        if (actor)
            SetActorCollision(actor, 1);
    }
    ActorAlertTimer = 0;
}
