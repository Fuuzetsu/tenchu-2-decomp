#include "actor_control.h"
#include "item.h"

void ControlCaltrops(ItemSlot *slot)
{
    ItemObject *object = &slot->object;
    int result;
    short collision;
    unsigned short flags;

    if (object->ticks == 0) {
        result = UpdateItemMotion(object);
        if (result < 0) {
            SetModelPartCollision(&object->part, 0);
            RemoveItem(slot);
            return;
        }
        if (result) {
            PlayActorSound((VECTOR *)object->part.coord.coord.t, 53);
            ActorCollisions[object->part.rotation.pad].owner = 0;
            object->owner = 0;
            object->ticks = 1;
        }
    }
    object->part.coord.flg = 0;
    DrawItem(slot);
    if (ActorCollisions[object->part.rotation.pad].position.pad) {
        NextModelCollision(0, 0);
        while ((collision = NextModelCollision(&object->part, -1)) >= 0) {
            flags = ActorCollisions[collision].offset.flags;
            if (flags & 0x2000) {
                SetModelPartCollision(&object->part, 0);
                RemoveItem(slot);
            } else if (!(flags & 0x200))
                object->state = 0;
        }
    }
}
