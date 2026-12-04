#include "actor_control.h"
#include "item.h"

void ControlSmokeBomb(ItemSlot *slot)
{
    ItemObject *object = &slot->object;
    VECTOR position;
    int result, ticks;

    if (!object->ticks) {
        result = UpdateItemMotion(object);
        if (result < 0)
            goto remove;
        if (result) {
            if (!object->state) {
                if (!(object->flags & ITEM_WATER_CONTACT))
                    ActorCollisions[object->part.rotation.pad].offset.flags = COLLISION_WEAPON | COLLISION_OBJECT | OBJECT_HIT_SMOKE;
            } else if (!(object->flags & ITEM_WATER_CONTACT)) {
                object->state >>= 1;
                object->velocity.pad = 16;
                object->velocity.vx >>= 1;
                object->velocity.vz >>= 1;
                object->velocity.vy = -(object->velocity.vy >> 1);
                goto draw;
            }
            object->ticks = 1;
        }
draw:
        object->part.coord.flg = 0;
        DrawItem(slot);
        return;
    }
    object->part.coord.flg = 0;
    DrawItem(slot);
    ticks = ++object->ticks;
    if (ticks > 80) {
remove:
        SetModelPartCollision(&slot->object.part, 0);
        RemoveItem(slot);
        return;
    }
    if (object->flags & ITEM_WATER_CONTACT)
        return;
    if ((ticks & 31) == 8 && ticks < 50) {
        position = *(VECTOR *)object->part.coord.coord.t;
        position.vy -= 600;
        SpawnSmoke(&position, SMOKE_FAST);
    } else if ((object->ticks & 63) == 16 && object->ticks < 20) {
        position = *(VECTOR *)object->part.coord.coord.t;
        position.vy -= 1500;
        SpawnSmoke(&position, SMOKE_LARGE);
    }
    if (object->ticks <= 64) {
        if (object->ticks > 32) {
            setVector(&ActorCollisions[object->part.rotation.pad].size,
                (unsigned short)object->ticks * 64 - 800, 4000, (unsigned short)object->ticks * 64 - 800);
        } else if (object->ticks == 6) {
            PlayActorSound((VECTOR *)object->part.coord.coord.t, 52);
        }
    }
}
