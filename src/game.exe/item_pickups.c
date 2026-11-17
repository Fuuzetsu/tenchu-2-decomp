#include "item.h"

int rand(void);

ItemObject *PlaceItemPickup(VECTOR *position, int item)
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

#include "../shared/item_drop.inc"
