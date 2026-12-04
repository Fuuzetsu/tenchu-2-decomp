#include "item.h"

int rand(void);

#if ARROW_HAS_FIRE_VARIANT
enum { FIRE_ARROW_DISTANCE = (-2147483647 - 1) };
#endif

void *SpawnArrow(VECTOR *position, VECTOR *direction)
{
    VECTOR along, up, backward;
    ItemSlot *slot;
    ItemObject *object;
    int result;

    slot = AllocateItem();
    slot->item = ITEM_ARROW;
    slot->handler = ITEM_HANDLER_ARROW;
    object = &slot->object;
#if ARROW_HAS_FIRE_VARIANT
    if (direction->pad == FIRE_ARROW_DISTANCE) {
        slot->item = ITEM_FIRE_ARROW;
        slot->handler = ITEM_HANDLER_FIRE_ARROW;
    }
#endif
    RegisterItem(slot);
    *(VECTOR *)object->part.coord.coord.t = *position;
    VectorNormal(direction, &object->velocity);
    object->state = 400;
    object->owner = 0;
    object->velocity.pad = 4;
    object->velocity.vx = object->velocity.vx * object->state >> 12;
    object->velocity.vy = object->velocity.vy * object->state >> 12;
    object->velocity.vz = object->velocity.vz * object->state >> 12;
    if (direction->pad < 0) {
        object->velocity.vy -= 100;
    } else if (direction->pad > 2048) {
        direction->pad -= rand() & 8191;
        result = SquareRoot0(object->velocity.vx * object->velocity.vx +
            object->velocity.vz * object->velocity.vz);
        if (result)
            object->velocity.vy -= (((direction->pad - 2000) << 4) >> 3) / result;
    }
    setVector(&backward, -object->velocity.vx, -object->velocity.vy, -object->velocity.vz);
    VectorNormal(&backward, &backward);
    if (object->velocity.vx == 0 && object->velocity.vz == 0) {
        setVector(&up, 0, 0, -object->velocity.vy);
    } else {
        setVector(&up, 0, -4096, 0);
    }
    OuterProduct12(&up, &backward, &along);
    VectorNormal(&along, &along);
    OuterProduct12(&backward, &along, &up);
    VectorNormal(&up, &up);
    object->part.coord.coord.m[0][0] = along.vx;
    object->part.coord.coord.m[1][0] = along.vy;
    object->part.coord.coord.m[2][0] = along.vz;
    object->part.coord.coord.m[0][1] = up.vx;
    object->part.coord.coord.m[1][1] = up.vy;
    object->part.coord.coord.m[2][1] = up.vz;
    object->part.coord.coord.m[0][2] = backward.vx;
    object->part.coord.coord.m[1][2] = backward.vy;
    object->part.coord.coord.m[2][2] = backward.vz;
    object->part.rotation.pad = -1;
    result = SetModelPartCollision(&object->part, 1);
    setVector(&ActorCollisions[result].size, 400, 200, 400);
    ActorCollisions[result].owner = 0;
#if ARROW_HAS_FIRE_VARIANT
    if (direction->pad == FIRE_ARROW_DISTANCE)
        ActorCollisions[result].offset.flags =
            COLLISION_WEAPON | COLLISION_OBJECT | COLLISION_PAIRED_IMPACT | OBJECT_HIT_FIRE_ARROW;
    else
#endif
        ActorCollisions[result].offset.flags = COLLISION_WEAPON | COLLISION_OBJECT | COLLISION_PAIRED_IMPACT | OBJECT_HIT_ARROW;
    return object;
}
