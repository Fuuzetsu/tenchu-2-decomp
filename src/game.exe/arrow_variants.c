#include "item.h"

ItemObject *SpawnPoisonArrow(VECTOR *position, VECTOR *direction)
{
    ItemObject *object = SpawnArrow(position, direction);

    ActorCollisions[object->part.rotation.pad].offset.flags =
        COLLISION_WEAPON | COLLISION_OBJECT | COLLISION_PAIRED_IMPACT | OBJECT_HIT_POISON_ARROW;
    return object;
}

ItemObject *SpawnNonWeaponArrow(VECTOR *position, VECTOR *direction)
{
    ItemObject *object = SpawnArrow(position, direction);

    ActorCollisions[object->part.rotation.pad].offset.flags =
        COLLISION_OBJECT | COLLISION_PAIRED_IMPACT | OBJECT_HIT_ARROW;
    return object;
}
