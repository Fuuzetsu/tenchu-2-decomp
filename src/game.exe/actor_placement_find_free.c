#include "actor_ai.h"

int FindFreeActorPlacement(void)
{
    int i;

    for (i = 0; i < 40; i++)
        if (ActorPlacements[i].kind == -1)
            return i;
    return -1;
}
