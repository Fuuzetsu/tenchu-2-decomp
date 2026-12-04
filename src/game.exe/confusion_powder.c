#include "actor_ai.h"
#include "item.h"

void *UseActorConfusionPowder(Actor *actor)
{
    VECTOR direction;
    ItemSlot *slot;
    ItemObject *object;
    VECTOR *position;
    int collision;

    slot = AllocateItem();
    position = GetModelWorldPoint(&actor->model->parts[2].coord, 0);
    slot->item = ITEM_CONFUSION_POWDER;
    slot->handler = ITEM_HANDLER_CONFUSION_POWDER;
    RegisterItem(slot);
    object = &slot->object;
    *(VECTOR *)object->part.coord.coord.t = *position;
    object->owner = actor;
    object->floor_height = GetTerrainHeight(object->part.coord.coord.t[0],
        object->part.coord.coord.t[1], object->part.coord.coord.t[2], TERRAIN_HEIGHT_SURFACE);
    object->part.coord.coord.t[1] = object->floor_height;
    GetMoveVector(&direction, 1, 0, actor->rotation->vy);
    object->part.coord.coord.t[0] += direction.vx >> 3;
    object->part.coord.coord.t[1] += direction.vy >> 3;
    object->part.coord.coord.t[2] += direction.vz >> 3;
    object->part.rotation.pad = -1;
    collision = SetModelPartCollision(&object->part, 1);
    setVector(&ActorCollisions[collision].size, 1500, 4000, 1500);
    ActorCollisions[collision].owner = actor;
    ActorCollisions[collision].offset.flags = COLLISION_WEAPON | COLLISION_OBJECT | OBJECT_HIT_CONFUSION_POWDER;
    SpawnConfusionPowder(position, actor->rotation->vy);
    return object;
}

void ControlConfusionPowder(ItemSlot *slot)
{
    if (slot->object.ticks++ > 30) {
        SetModelPartCollision(&slot->object.part, 0);
        RemoveItem(slot);
    }
}
