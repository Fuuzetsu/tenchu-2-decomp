#include "actor_ai.h"

int FindFreeActorRoute(void)
{
    int i;

    for (i = 1; i < 20; i++)
        if (ActorRoutes[i].owner == -1)
            return i;
    return -1;
}
