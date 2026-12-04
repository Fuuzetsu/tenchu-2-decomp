#include "item.h"

void *FireActorGun(Actor *actor, Actor *target, VECTOR *direction)
{
    SVECTOR step;
    VECTOR *position;
    ItemSlot *slot;
    ItemObject *object;
    int result;

    slot = AllocateItem();
    position = GetModelWorldPoint(&actor->model->parts[11].coord, 0);
    PlayActorSound(position, 58);
    slot->item = ITEM_GUNSHOT;
    slot->handler = ITEM_HANDLER_GUN;
    RegisterItem(slot);
    object = &slot->object;
    object->part.coord.coord = IdentityMatrix;
    *(VECTOR *)object->part.coord.coord.t = *position;
    VectorNormal(direction, &object->velocity);
    setVector(&step, object->velocity.vx >> 4, object->velocity.vy >> 4, object->velocity.vz >> 4);
    object->velocity.pad = 0;
    object->owner = actor;
    object->ticks = 0;
    object->target.actor = target;
    if (target) {
        object->state = GetHorizontalDistance(object->owner->position, target->position) - 600;
        if (object->state < 0)
            object->state = 0;
        position = TraceItemAim((VECTOR *)object->part.coord.coord.t, &step, (object->state << 8) >> 16);
        if (position) {
            *(VECTOR *)object->part.coord.coord.t = *position;
            object->state = 0;
        }
    } else {
        position = TraverseTerrainRay((VECTOR *)object->part.coord.coord.t, &step, -1);
        if (position) {
            *(VECTOR *)object->part.coord.coord.t = *position;
            object->state = 0;
        } else
            object->state = 16000;
    }
    if (object->state) {
        object->part.coord.coord.t[0] += object->state * object->velocity.vx >> 12;
        object->part.coord.coord.t[1] += object->state * object->velocity.vy >> 12;
        object->part.coord.coord.t[2] += object->state * object->velocity.vz >> 12;
    }
    object->part.rotation.pad = -1;
    result = SetModelPartCollision(&object->part, 1);
    setVector(&ActorCollisions[result].size, 800, 1200, 800);
    ActorCollisions[result].owner = actor;
    ActorCollisions[result].offset.flags = COLLISION_WEAPON | COLLISION_OBJECT | OBJECT_HIT_GUNSHOT;
    return object;
}
