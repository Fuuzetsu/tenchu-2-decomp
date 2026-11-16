#include "actor_ai.h"

int AddActorPlacement(short kind, unsigned short thinking, VECTOR *position, short yaw)
{
    ActorPlacement *placement;
    int index = FindFreeActorPlacement();

    if (index == -1)
        return -1;
    placement = &ActorPlacements[index];
    placement->kind = kind;
    placement->thinking = thinking;
    placement->x = position->vx;
    placement->y = position->vy;
    placement->z = position->vz;
    placement->yaw = yaw;
    placement->route = 0;
    return index;
}
