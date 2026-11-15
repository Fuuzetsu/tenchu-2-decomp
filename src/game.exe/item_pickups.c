#include "item.h"

int rand(void);

ItemObject *PlaceItemPickup(VECTOR *position, short item)
{
    ItemSlot *slot;
    ItemObject *object;
    int collision;

    slot = AllocateItem();
    slot->item = item;
    slot->handler = 0x18;
    RegisterItem(slot);
    object = &slot->object;
    object->part.coord.coord = IdentityMatrix;
    *(VECTOR *)object->part.coord.coord.t = *position;
    object->part.rotation.pad = -1;
    collision = SetModelPartCollision(&object->part, 1);
    setVector(&ActorCollisions[collision].size, 400, 400, 400);
    ActorCollisions[collision].owner = 0;
    ActorCollisions[collision].offset.flags = item | 0x1200;
    return object;
}

ItemObject *DropHeldActorItem(Actor *actor, VECTOR *position, int item)
{
    ItemSlot *slot;
    ItemObject *object;
    int height;
    int collision;

    slot = AllocateItem();
    slot->item = item;
    slot->handler = 0x1a;
    RegisterItem(slot);
    object = &slot->object;
    object->part.coord.coord = IdentityMatrix;
    if (!actor)
        *(VECTOR *)object->part.coord.coord.t = *position;
    else {
        if (position)
            *(VECTOR *)object->part.coord.coord.t = *position;
        else
            *(VECTOR *)object->part.coord.coord.t = *GetModelWorldPoint(&actor->model->parts[1].coord, 0);
        object->owner = actor;
    }
    object->state = 1;
    GetMoveVector(&object->velocity, 1, 0, rand() & 4095);
    object->velocity.vy = -200;
    object->velocity.pad = 32;
    object->velocity.vx >>= 6;
    object->velocity.vz >>= 6;
    height = GetTerrainHeight(object->part.coord.coord.t[0],
        object->part.coord.coord.t[1], object->part.coord.coord.t[2], 1);
    if (height == TERRAIN_MISSING)
        object->floor_height = object->part.coord.coord.t[1];
    else
        object->floor_height = height - 60;
    object->part.rotation.pad = -1;
    collision = SetModelPartCollision(&object->part, 1);
    setVector(&ActorCollisions[collision].size, 400, 400, 400);
    ActorCollisions[collision].owner = object->owner;
    ActorCollisions[collision].offset.flags = item | 0x1200;
    return object;
}
