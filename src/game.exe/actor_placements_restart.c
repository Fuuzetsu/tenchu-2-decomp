#include "actor_ai.h"

void RestartAllPlacedActors(void)
{
    Actor *actor;
    int i;

    for (i = 0; i < 40; i++) {
        actor = ResetPlacedActor(i, 1);
        if (actor)
            SetActorCollision(actor, 1);
    }
    ActorAlertTimer = 0;
}
