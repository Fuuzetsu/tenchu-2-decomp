#include "actor_control.h"
#include "item.h"

void *UseActorFireBreath(Actor *actor)
{
    VECTOR direction;
    ItemSlot *slot;
    ItemObject *object;
    VECTOR *position;

    slot = AllocateItem();
    position = GetModelWorldPoint(&actor->model->parts[1].coord, 0);
    slot->item = ITEM_FIRE_BREATH;
    slot->handler = ITEM_HANDLER_FIRE_BREATH;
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
    return object;
}

#define EMIT_BLAST(yaw_offset) \
    GetMoveVector(&position, 1, 0, object->owner->rotation->vy + (yaw_offset)); \
    position.vx >>= 1; \
    position.vy = phase * -1024; \
    position.vz >>= 1; \
    position.vx += object->part.coord.coord.t[0]; \
    position.vy += 1024 + object->part.coord.coord.t[1]; \
    position.vz += object->part.coord.coord.t[2]; \
    SpawnFireBlast(object->owner, &position)

void ControlFireBreath(ItemSlot *slot)
{
    /* GetMoveVector leaves the fourth word for each blast to copy unchanged. */
    VECTOR position;
    ItemObject *object = &slot->object;
    int ticks, phase;

    if (object->ticks++ >= 16) {
        RemoveItem(slot);
        return;
    }
    ticks = object->ticks;
    if ((ticks & 3) == 3) {
        phase = ticks >> 2;
        EMIT_BLAST(0);
        EMIT_BLAST(-682);
        EMIT_BLAST(682);
        if (phase == 0)
            PlayActorSound((VECTOR *)object->part.coord.coord.t, 51);
    }
}

#undef EMIT_BLAST
