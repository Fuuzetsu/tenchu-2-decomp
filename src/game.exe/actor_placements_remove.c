#include "actor_ai.h"

void RemoveAllPlacedActors(void)
{
    int i;

    for (i = 0; i < ACTOR_PLACEMENT_COUNT; i++)
        if (ActorPlacements[i].kind != -1)
            RemovePlacedActor(i);
    ActorUnknownE848 = 0;
}
