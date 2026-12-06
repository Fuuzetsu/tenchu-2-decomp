#include "item.h"
#include "audio.h"

void *SpawnSpearTrap(VECTOR *position, VECTOR *direction)
{
    VECTOR along, up, backward;
    ItemSlot *slot;
    ItemObject *object;
    int collision;

    slot = AllocateItem();
    slot->item = ITEM_SPEAR_TRAP;
    slot->handler = ITEM_HANDLER_SPEAR_TRAP;
    RegisterItem(slot);
    object = &slot->object;
    *(VECTOR *)object->part.coord.coord.t = *position;
    VectorNormal(direction, &object->velocity);
    object->state = 400;
    object->velocity.vx = object->velocity.vx * object->state >> 12;
    object->velocity.vy = object->velocity.vy * object->state >> 12;
    object->velocity.vz = object->velocity.vz * object->state >> 12;
    object->velocity.pad = 0;
    object->owner = 0;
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
    collision = SetModelPartCollision(&object->part, 1);
    setVector(&ActorCollisions[collision].size, 400, 200, 400);
    ActorCollisions[collision].owner = 0;
    ActorCollisions[collision].offset.flags = COLLISION_WEAPON | COLLISION_OBJECT | OBJECT_HIT_ARROW;
    return object;
}

void ControlSpearTrap(ItemSlot *slot)
{
    ItemObject *object = &slot->object;
    short collision;

    if (object->ticks++ <= 4) {
        UpdateItemMotion(object);
    } else if (object->ticks >= 35) {
        if (object->ticks == 35) {
            setVector(&object->velocity, -object->velocity.vx,
                -object->velocity.vy, -object->velocity.vz);
        } else if (object->ticks < 40) {
            UpdateItemMotion(object);
        } else {
            SetModelPartCollision(&object->part, 0);
            RemoveItem(slot);
        }
    }
    object->part.coord.flg = 0;
    DrawItem(slot);
    if (ActorCollisions[object->part.rotation.pad].position.pad) {
        NextModelCollision(0, 0);
        while ((collision = NextModelCollision(&object->part, -1)) >= 0) {
            if (ActorCollisions[collision].offset.flags & COLLISION_BODY) {
                PlayActorSound((VECTOR *)object->part.coord.coord.t, ACTOR_SOUND_PROJECTILE_BODY_HIT);
                SetModelPartCollision(&object->part, 0);
            }
        }
    }
}
