#include "actor_ai.h"

void ClearActorPlacements(void)
{
    int i;

    for (i = 0; i < 40; i++) {
        ActorPlacements[i].kind = -1;
        ActorPlacements[i].route = 0;
    }
    for (i = 0; i < 20; i++) {
        ActorRoutes[i].owner = -1;
        ActorRoutes[i].count = 0;
    }
}
