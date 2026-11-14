#include "actor_control.h"

int abs(int value);

int FindNearbyCollision(short id, VECTOR *origin)
{
    ActorCollision *collision;

    if (origin != 0)
    {
        NearbyCollisionOrigin = origin;
        NearbyCollisionExcluded = id;
        NearbyCollisionIndex = -1;
        return -1;
    }
    if (GameTick & 63)
        return NearbyCollisionIndex;

    collision = ActorCollisions;
    for (NearbyCollisionIndex = 0; NearbyCollisionIndex < ActorCollisionCount;
         NearbyCollisionIndex++, collision++)
    {
        if (NearbyCollisionIndex == NearbyCollisionExcluded)
            continue;
        if (!(collision->offset.flags & COLLISION_OBJECT) ||
            (collision->offset.flags & 0x8240))
            continue;
        if (abs(collision->position.vx - NearbyCollisionOrigin->vx) < 2000 &&
            abs(collision->position.vy - NearbyCollisionOrigin->vy) < 2000 &&
            abs(collision->position.vz - NearbyCollisionOrigin->vz) < 2000)
            break;
    }
    if (NearbyCollisionIndex == ActorCollisionCount)
        NearbyCollisionIndex = -1;
    return NearbyCollisionIndex;
}
