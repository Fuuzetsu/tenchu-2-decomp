#include "item.h"

void *ThrowActorShuriken(Actor *actor, VECTOR *direction)
{
    VECTOR along, up;
    VECTOR *position;
    ItemSlot *slot;
    ItemObject *object;
    int collision;

    slot = AllocateItem();
    position = GetModelWorldPoint(&actor->model->parts[11].coord, 0);
    slot->item = ITEM_SHURIKEN;
    slot->handler = ITEM_HANDLER_SHURIKEN;
    RegisterItem(slot);
    object = &slot->object;
    *(VECTOR *)object->part.coord.coord.t = *position;
    VectorNormal(direction, &object->velocity);
    object->velocity.pad = 0;
    object->owner = actor;
    object->state = 500;
    object->trail = CreateWeaponTrail();
    if (object->velocity.vx == 0 && object->velocity.vz == 0) {
        setVector(&up, 0, 0, -object->velocity.vy);
    } else {
        setVector(&up, 0, 4096, 0);
    }
    OuterProduct12(&up, &object->velocity, &along);
    VectorNormal(&along, &along);
    OuterProduct12(&object->velocity, &along, &up);
    VectorNormal(&up, &up);
    object->part.coord.coord.m[0][0] = -along.vx;
    object->part.coord.coord.m[1][0] = -along.vy;
    object->part.coord.coord.m[2][0] = -along.vz;
    object->part.coord.coord.m[0][1] = up.vx;
    object->part.coord.coord.m[1][1] = up.vy;
    object->part.coord.coord.m[2][1] = up.vz;
    object->part.coord.coord.m[0][2] = -object->velocity.vx;
    object->part.coord.coord.m[1][2] = -object->velocity.vy;
    object->part.coord.coord.m[2][2] = -object->velocity.vz;
    object->part.rotation.pad = -1;
    collision = SetModelPartCollision(&object->part, 1);
    setVector(&ActorCollisions[collision].size, 400, 100, 400);
    ActorCollisions[collision].owner = actor;
    ActorCollisions[collision].offset.flags =
        COLLISION_WEAPON | COLLISION_OBJECT | COLLISION_PAIRED_IMPACT | OBJECT_HIT_BLADE;
    return object;
}
