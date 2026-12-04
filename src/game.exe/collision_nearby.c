#include "actor_control.h"

int abs(int value);

enum {
    NEARBY_COLLISION_PERIOD = 64,
    NEARBY_COLLISION_RANGE = 2000
};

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
    /* Other ticks return the cached index, even after collision compaction. */
    if (GameTick & (NEARBY_COLLISION_PERIOD - 1))
        return NearbyCollisionIndex;

    collision = ActorCollisions;
    for (NearbyCollisionIndex = 0; NearbyCollisionIndex < ActorCollisionCount;
         NearbyCollisionIndex++, collision++)
    {
        if (NearbyCollisionIndex == NearbyCollisionExcluded)
            continue;
        if (!(collision->offset.flags & COLLISION_OBJECT) ||
            (collision->offset.flags &
             (COLLISION_DISABLED | COLLISION_NON_SOLID | COLLISION_PAIRED_IMPACT)))
            continue;
        if (abs(collision->position.vx - NearbyCollisionOrigin->vx) < NEARBY_COLLISION_RANGE &&
            abs(collision->position.vy - NearbyCollisionOrigin->vy) < NEARBY_COLLISION_RANGE &&
            abs(collision->position.vz - NearbyCollisionOrigin->vz) < NEARBY_COLLISION_RANGE)
            break;
    }
    if (NearbyCollisionIndex == ActorCollisionCount)
        NearbyCollisionIndex = -1;
    return NearbyCollisionIndex;
}
