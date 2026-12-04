#include "actor_ai.h"

void ClearActorPlacements(void)
{
    int i;

    for (i = 0; i < ACTOR_PLACEMENT_COUNT; i++) {
        ActorPlacements[i].kind = -1;
        ActorPlacements[i].route = 0;
    }
    for (i = 0; i < ACTOR_ROUTE_COUNT; i++) {
        ActorRoutes[i].owner = -1;
        ActorRoutes[i].count = 0;
    }
}
