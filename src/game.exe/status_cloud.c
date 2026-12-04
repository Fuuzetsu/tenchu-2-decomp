#include "item.h"

ItemObject *SpawnSmokeTrap(VECTOR *position, VECTOR *direction)
{
    ItemObject *object = SpawnSpitProjectile(position, direction);

    ActorCollisions[object->part.rotation.pad].offset.flags = COLLISION_WEAPON | COLLISION_OBJECT | OBJECT_HIT_SMOKE;
    return object;
}

ItemObject *SpawnPoisonCloud(VECTOR *position, VECTOR *direction)
{
    ItemObject *object = SpawnSpitProjectile(position, direction);

    ActorCollisions[object->part.rotation.pad].offset.flags = COLLISION_WEAPON | COLLISION_OBJECT | OBJECT_HIT_POISON_CLOUD;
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
    ActorCollisions[collision].offset.flags = COLLISION_WEAPON | COLLISION_OBJECT | OBJECT_HIT_SLEEP_GAS;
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
                ActorCollisions[object->part.rotation.pad].offset.flags & OBJECT_HIT_KIND_MASK;

            if (collision_kind == OBJECT_HIT_SMOKE)
                SpawnDispersingSmoke((VECTOR *)object->part.coord.coord.t,
                    &object->velocity, DISPERSING_SMOKE_GRAY);
            else if (collision_kind == OBJECT_HIT_POISON_CLOUD)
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
