#include "actor_ai.h"
#include "item.h"
#include "model_draw.h"

void ControlFireArrow(ItemSlot *slot)
{
    VECTOR along, up, backward;
    ItemObject *object = &slot->object;
    GsSPRITE *sprite;
    int result, depth, collision, scale;

    if (object->ticks) {
        setVector(&ActorCollisions[object->part.rotation.pad].size,
            (unsigned short)object->ticks << 9,
            (unsigned short)object->ticks << 9,
            (unsigned short)object->ticks << 9);
        if (++object->ticks < 5)
            return;
        goto remove;
    }
    result = UpdateItemMotion(object);
    if (result < 0) {
remove:
        SetModelPartCollision(&slot->object.part, 0);
        RemoveItem(slot);
        return;
    }
    /* Water changes the next controller; the current fire-arrow update continues. */
    if (object->flags & ITEM_WATER_CONTACT)
        slot->handler = ITEM_HANDLER_ARROW;
    if (result || !object->state) {
        if (!(object->flags & ITEM_WATER_CONTACT)) {
            object->flags |= ITEM_FIRE_ARROW_DETONATED;
            object->ticks = 1;
            ActorCollisions[object->part.rotation.pad].offset.flags |= COLLISION_BLAST;
            SpawnExplosion((VECTOR *)object->part.coord.coord.t, EXPLOSION_SMALL);
            SetActorAlertPosition(ACTOR_ALERT_FULL_DURATION, (VECTOR *)object->part.coord.coord.t);
        } else {
            SetModelPartCollision(&object->part, 0);
            RemoveItem(slot);
        }
    }
    VectorNormal(&object->velocity, &backward);
    backward.vx = -backward.vx;
    backward.vy = -backward.vy;
    backward.vz = -backward.vz;
    if (backward.vx == 0 && backward.vz == 0) {
        setVector(&up, 0, 0, -backward.vy);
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
    object->part.coord.flg = 0;
    DrawItem(slot);
    sprite = &FlameSprites[GameTick & 3];
    UpdateModelPart(&object->part);
    depth = ProjectModelPoint(&object->part.coord, (long *)&sprite->x);
    if (depth > 0) {
        scale = 0x258000 / (depth << 2);
        sprite->rotate = 0;
        sprite->scaley = sprite->scalex = scale;
        DrawSprite(sprite, depth);
    }
    if (!(GameTick & 3))
        SpawnSmoke((VECTOR *)object->part.coord.coord.t, SMOKE_PUFF);
    if (ActorCollisions[object->part.rotation.pad].position.pad) {
        NextModelCollision(0, 0);
        while ((collision = (short)NextModelCollision(&object->part, -1)) >= 0) {
            if (!(ActorCollisions[collision].offset.flags & COLLISION_NON_SOLID)) {
                SpawnExplosion((VECTOR *)object->part.coord.coord.t, EXPLOSION_SMALL);
                ActorCollisions[object->part.rotation.pad].offset.flags |= COLLISION_BLAST;
                object->ticks = 1;
                SetActorAlertPosition(ACTOR_ALERT_THREE_QUARTER_DURATION,
                    (VECTOR *)object->part.coord.coord.t);
            }
        }
    }
}
