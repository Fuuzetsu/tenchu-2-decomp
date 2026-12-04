#include "actor.h"
#include "system.h"

void *memset(void *target, int value, unsigned int bytes);

short SetModelPartCollision(ModelPart *part, short enabled)
{
    short index;

    if (enabled)
    {
        /* Retail checks capacity even when this part already has a slot. */
        if (ActorCollisionCount >= ACTOR_COLLISION_CAPACITY)
            SystemOut(CollisionOverflowMessage);
        index = part->rotation.pad;
        if (index >= 0)
            return index;
        index = ActorCollisionCount++;
        memset(&ActorCollisions[index], 0, sizeof(ActorCollision));
        part->rotation.pad = index;
        ActorCollisions[index].part = part;
    }
    else if (part->rotation.pad >= 0)
    {
        ActorCollisions[part->rotation.pad].offset.flags |= COLLISION_REMOVED;
        part->rotation.pad = -1;
    }
    return part->rotation.pad;
}
