#include "item.h"

ItemObject *SpawnPoisonSpearTrap(VECTOR *position, VECTOR *direction)
{
    ItemObject *object = SpawnSpearTrap(position, direction);

    ActorCollisions[object->part.rotation.pad].offset.flags = 0x505a;
    return object;
}
