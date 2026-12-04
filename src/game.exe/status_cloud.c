#include "item.h"

ItemObject *SpawnSmokeTrap(VECTOR *position, VECTOR *direction)
{
    ItemObject *object = SpawnSpitProjectile(position, direction);

    ActorCollisions[object->part.rotation.pad].offset.flags = 0x500a;
    return object;
}

ItemObject *SpawnPoisonCloud(VECTOR *position, VECTOR *direction)
{
    ItemObject *object = SpawnSpitProjectile(position, direction);

    ActorCollisions[object->part.rotation.pad].offset.flags = 0x501c;
    return object;
}

ItemObject *SpawnSpitProjectile(VECTOR *position, VECTOR *direction)
{
    ItemSlot *slot;
    ItemObject *object;
    int collision;

    slot = AllocateItem();
    slot->item = ITEM_STATUS_CLOUD;
    slot->handler = ITEM_HANDLER_STATUS_CLOUD;
    RegisterItem(slot);
    object = &slot->object;
    object->owner = 0;
    object->part.coord.coord = IdentityMatrix;
    *(VECTOR *)object->part.coord.coord.t = *position;
    object->state = 0;
    object->velocity = *direction;
    object->part.rotation.pad = -1;
    collision = SetModelPartCollision(&object->part, 1);
    setVector(&ActorCollisions[collision].size, 40, 20, 40);
    ActorCollisions[collision].owner = 0;
    ActorCollisions[collision].offset.flags = 0x5012;
    return object;
}

void ControlStatusCloud(ItemSlot *slot)
{
    ItemObject *object = &slot->object;

    object->part.coord.flg = 0;
    if (++object->ticks >= 81) {
        SetModelPartCollision(&object->part, 0);
        RemoveItem(slot);
    } else {
        if ((object->ticks & 63) == 1 && object->ticks < 20) {
            unsigned short collision_kind =
                ActorCollisions[object->part.rotation.pad].offset.flags & 63;

            if (collision_kind == 10)
                SpawnDispersingSmoke((VECTOR *)object->part.coord.coord.t,
                    &object->velocity, DISPERSING_SMOKE_GRAY);
            else if (collision_kind == 28)
                SpawnDispersingSmoke((VECTOR *)object->part.coord.coord.t,
                    &object->velocity, DISPERSING_SMOKE_GREEN);
            else
                SpawnDispersingSmoke((VECTOR *)object->part.coord.coord.t,
                    &object->velocity, DISPERSING_SMOKE_RED);
        }
        if (object->ticks < 65)
            if (object->ticks > 32)
                setVector(&ActorCollisions[object->part.rotation.pad].size,
                    (short)object->ticks << 6, 4000, (short)object->ticks << 6);
    }
}
