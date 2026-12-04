#include "item.h"

ItemObject *PlaceActorHealingRice(Actor *actor)
{
    ItemSlot *slot;
    ItemObject *object;
    VECTOR *position;
    int height;

    slot = AllocateItem();
    slot->item = ITEM_HEALING_RICE;
    slot->handler = ITEM_HANDLER_ACTIVATE_PICKUP;
    RegisterItem(slot);
    object = &slot->object;
    position = GetModelWorldPoint(&actor->model->parts[11].coord, 0);
    GetMoveVector(&object->velocity, 1, 0, actor->rotation->vy);
    object->part.coord.coord = IdentityMatrix;
    *(VECTOR *)object->part.coord.coord.t = *position;
    object->part.rotation.vy = actor->rotation->vy;
    object->owner = actor;
    object->state = 0;
    height = GetTerrainHeight(
        object->part.coord.coord.t[0] + (object->velocity.vx >> 2) + (object->velocity.vx >> 4),
        object->part.coord.coord.t[1],
        object->part.coord.coord.t[2] + (object->velocity.vz >> 2) + (object->velocity.vz >> 4), TERRAIN_HEIGHT_SURFACE);
    if (height == TERRAIN_MISSING || (TerrainCurrentNode->material & TERRAIN_WATER))
        height = GetTerrainHeight(object->part.coord.coord.t[0],
            object->part.coord.coord.t[1], object->part.coord.coord.t[2], TERRAIN_HEIGHT_SURFACE);
    else {
        object->part.coord.coord.t[0] += (object->velocity.vx >> 2) + (object->velocity.vx >> 4);
        object->part.coord.coord.t[2] += (object->velocity.vz >> 2) + (object->velocity.vz >> 4);
    }
    object->floor_height = height;
    object->part.coord.coord.t[1] = height;
    return object;
}

void ActivateItemPickup(ItemSlot *slot)
{
    slot->handler = ITEM_HANDLER_PICKUP;
}
