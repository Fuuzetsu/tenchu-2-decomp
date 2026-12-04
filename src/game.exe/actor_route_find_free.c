#include "actor_ai.h"

int FindFreeActorRoute(void)
{
    int i;

    for (i = 1; i < ACTOR_ROUTE_COUNT; i++)
        if (ActorRoutes[i].owner == -1)
            return i;
    return -1;
}
