#include "actor_ai.h"
#include "item.h"

int rand(void);

void ControlGrenade(ItemSlot *slot)
{
    ItemObject *object = &slot->object;
    int result, ticks;
    unsigned short flags;

    result = UpdateItemMotion(object);
    if (result < 0)
        goto remove;
    ticks = object->ticks;
    if (ticks >= 256) {
        ticks -= 255;
        setVector(&ActorCollisions[object->part.rotation.pad].size,
            ticks * 512, ticks * 512, ticks * 512);
        if (++slot->object.ticks < 260)
            return;
remove:
        SetModelPartCollision(&slot->object.part, 0);
        RemoveItem(slot);
        return;
    }
    object->ticks = ticks + 1;
    if (!(ticks & 3))
        SpawnFuseSparks((VECTOR *)object->part.coord.coord.t);
    if (result) {
        if (object->state && !(object->flags & 1)) {
            object->state >>= 1;
            object->velocity.pad = 16;
            object->velocity.vx >>= 1;
            object->velocity.vz >>= 1;
            object->velocity.vy = -(object->velocity.vy >> 1);
        } else {
            ActorCollisions[object->part.rotation.pad].owner = 0;
            if (!(object->flags & 1)) {
                if (rand() & 3) {
                    object->ticks = 256;
                    ActorCollisions[object->part.rotation.pad].offset.flags |= COLLISION_BLAST;
                    SpawnExplosion((VECTOR *)object->part.coord.coord.t, 1);
                    SetActorAlertPosition(ACTOR_ALERT_THREE_QUARTER_DURATION,
                        (VECTOR *)object->part.coord.coord.t);
                    goto draw;
                }
            }
            slot->handler = ITEM_HANDLER_PICKUP;
            object->ticks = 0;
            ActorCollisions[object->part.rotation.pad].offset.flags &= ~COLLISION_WEAPON;
        }
    }
draw:
    object->part.coord.flg = 0;
    DrawItem(slot);
    if (ActorCollisions[object->part.rotation.pad].position.pad) {
        NextModelCollision(0, 0);
        while ((ticks = (short)NextModelCollision(&object->part, -1)) >= 0) {
            flags = ActorCollisions[ticks].offset.flags;
            if (flags & COLLISION_BODY)
                goto explode;
            if (flags & COLLISION_BLAST) {
explode:
                object->ticks = 256;
                ActorCollisions[object->part.rotation.pad].offset.flags |= COLLISION_BLAST;
                SpawnExplosion((VECTOR *)object->part.coord.coord.t, 1);
                SetActorAlertPosition(ACTOR_ALERT_THREE_QUARTER_DURATION,
                    (VECTOR *)object->part.coord.coord.t);
            } else if (!(flags & COLLISION_NON_SOLID)) {
                object->state = 0;
            }
        }
    }
}
