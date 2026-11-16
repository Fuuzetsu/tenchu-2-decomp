#include "item.h"

ItemObject *SpawnPoisonArrow(VECTOR *position, VECTOR *direction)
{
    ItemObject *object = SpawnArrow(position, direction);

    ActorCollisions[object->part.rotation.pad].offset.flags = 0x505a;
    return object;
}

ItemObject *SpawnNonWeaponArrow(VECTOR *position, VECTOR *direction)
{
    ItemObject *object = SpawnArrow(position, direction);

    ActorCollisions[object->part.rotation.pad].offset.flags = 0x1056;
    return object;
}
