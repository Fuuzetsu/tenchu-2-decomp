#include "actor_control.h"
#include "item.h"

void ControlSleepingBomb(ItemSlot *slot)
{
    ItemObject *object = &slot->object;
    int result, collision;

    if (!object->ticks) {
        result = UpdateItemMotion(object);
        if (result < 0) {
            SetModelPartCollision(&slot->object.part, 0);
            RemoveItem(slot);
            return;
        }
        if (result) {
            if (!object->state) {
                if (!(object->flags & ITEM_WATER_CONTACT))
                    ActorCollisions[object->part.rotation.pad].offset.flags = COLLISION_WEAPON | COLLISION_OBJECT | OBJECT_HIT_SLEEP_GAS;
            } else if (!(object->flags & ITEM_WATER_CONTACT)) {
                object->state >>= 1;
                object->velocity.pad = 16;
                object->velocity.vx >>= 1;
                object->velocity.vz >>= 1;
                object->velocity.vy = -(object->velocity.vy >> 1);
                goto contacts;
            }
            object->ticks = 1;
        }
contacts:
        if (ActorCollisions[object->part.rotation.pad].position.pad) {
            NextModelCollision(0, 0);
            while ((collision = (short)NextModelCollision(&object->part, -1)) >= 0) {
                if (!(ActorCollisions[collision].offset.flags & COLLISION_NON_SOLID)) {
                    object->velocity.vx = 0;
                    object->velocity.vz = 0;
                    object->state = 0;
                }
            }
        }
    } else if (object->ticks <= 95) {
        if (!(object->flags & ITEM_WATER_CONTACT)) {
            if ((object->ticks & 15) == 1)
                SpawnSleepGas((VECTOR *)object->part.coord.coord.t, (short)object->ticks);
            if (object->ticks > 32) {
                setVector(&ActorCollisions[object->part.rotation.pad].size, 4000, 4000, 4000);
            } else {
                setVector(&ActorCollisions[object->part.rotation.pad].size,
                    (unsigned short)object->ticks << 7, 4000, (unsigned short)object->ticks << 7);
            }
        }
        object->ticks++;
    } else {
        SetModelPartCollision(&object->part, 0);
        RemoveItem(slot);
        return;
    }
    object->part.coord.flg = 0;
    DrawItem(slot);
}
