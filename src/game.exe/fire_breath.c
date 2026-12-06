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
    /* Use the incremented tick: bursts occur at 3, 7, 11 and 15. */
    ticks = object->ticks;
    if ((ticks & 3) == 3) {
        phase = ticks >> 2;
        /* Center, then the two sides of the fan. Each call reads the live yaw. */
        GetMoveVector(&position, 1, 0, object->owner->rotation->vy);
        position.vx >>= 1;
        position.vy = phase * -1024;
        position.vz >>= 1;
        position.vx += object->part.coord.coord.t[0];
        position.vy += 1024 + object->part.coord.coord.t[1];
        position.vz += object->part.coord.coord.t[2];
        SpawnFireBlast(object->owner, &position);

        GetMoveVector(&position, 1, 0, object->owner->rotation->vy - 682);
        position.vx >>= 1;
        position.vy = phase * -1024;
        position.vz >>= 1;
        position.vx += object->part.coord.coord.t[0];
        position.vy += 1024 + object->part.coord.coord.t[1];
        position.vz += object->part.coord.coord.t[2];
        SpawnFireBlast(object->owner, &position);

        GetMoveVector(&position, 1, 0, object->owner->rotation->vy + 682);
        position.vx >>= 1;
        position.vy = phase * -1024;
        position.vz >>= 1;
        position.vx += object->part.coord.coord.t[0];
        position.vy += 1024 + object->part.coord.coord.t[1];
        position.vz += object->part.coord.coord.t[2];
        SpawnFireBlast(object->owner, &position);

        if (phase == 0)
            PlayActorSound((VECTOR *)object->part.coord.coord.t, ACTOR_SOUND_BLAST);
    }
}
