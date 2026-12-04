#include "actor_ai.h"
#include "item.h"

void *SpawnFireBlast(Actor *owner, VECTOR *position)
{
    ItemSlot *slot;
    ItemObject *object;
    int collision;

    slot = AllocateItem();
    slot->item = ITEM_GRENADE;
    slot->handler = ITEM_HANDLER_FIRE_BLAST;
    RegisterItem(slot);
    object = &slot->object;
    object->part.coord.coord = IdentityMatrix;
    *(VECTOR *)object->part.coord.coord.t = *position;
    object->owner = owner;
    SetActorAlertPosition(ACTOR_ALERT_THREE_QUARTER_DURATION, (VECTOR *)object->part.coord.coord.t);
    SpawnExplosion((VECTOR *)object->part.coord.coord.t, EXPLOSION_SMALL_SILENT);
    object->part.rotation.pad = -1;
    collision = SetModelPartCollision(&object->part, 1);
    setVector(&ActorCollisions[collision].size, 400, 400, 400);
    ActorCollisions[collision].owner = owner;
    ActorCollisions[collision].offset.flags = COLLISION_WEAPON | COLLISION_OBJECT | COLLISION_BLAST | OBJECT_HIT_GRENADE;
    return object;
}

void ControlFireBlast(ItemSlot *slot)
{
    ItemObject *object = &slot->object;
    short size = (unsigned short)++object->ticks << 9;

    setVector(&ActorCollisions[object->part.rotation.pad].size, size, size, size);
    if (object->ticks > 3) {
        SetModelPartCollision(&object->part, 0);
        RemoveItem(slot);
    }
}
