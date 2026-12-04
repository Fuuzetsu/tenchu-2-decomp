#include "item.h"

void *FireActorPoisonDart(Actor *actor, VECTOR *direction)
{
    VECTOR *position;
    ItemSlot *slot;
    ItemObject *object;
    int collision;

    slot = AllocateItem();
    position = GetModelWorldPoint(&actor->model->parts[11].coord, 0);
    slot->item = ITEM_POISON_DART;
    slot->handler = ITEM_HANDLER_POISON_DART;
    RegisterItem(slot);
    object = &slot->object;
    object->part.coord.coord = IdentityMatrix;
    *(VECTOR *)object->part.coord.coord.t = *position;
    VectorNormal(direction, &object->velocity);
    object->state = 700;
    object->velocity.pad = 0;
    object->owner = actor;
    object->velocity.pad = 0;
    object->velocity.vx = object->velocity.vx * object->state >> 12;
    object->velocity.vy = object->velocity.vy * object->state >> 12;
    object->velocity.vz = object->velocity.vz * object->state >> 12;
    object->trail = CreateWeaponTrail();
    object->trail->interval = 2;
    object->part.rotation.pad = -1;
    collision = SetModelPartCollision(&object->part, 1);
    setVector(&ActorCollisions[collision].size, 400, 400, 400);
    ActorCollisions[collision].owner = actor;
    ActorCollisions[collision].offset.flags = COLLISION_WEAPON | COLLISION_OBJECT | OBJECT_HIT_POISON_DART;
    return object;
}
