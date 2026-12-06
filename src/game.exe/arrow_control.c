#include "item.h"

void ControlArrow(ItemSlot *slot)
{
    VECTOR along, up, backward;
    MATRIX inverse;
    ItemObject *object = &slot->object;
    int result, collision;
    unsigned short flags;

    result = UpdateItemMotion(object);
    if (result < 0) {
        SetModelPartCollision(&object->part, 0);
        RemoveItem(slot);
        return;
    }
    if (result || !object->state) {
        PlayActorSound((VECTOR *)object->part.coord.coord.t, ACTOR_SOUND_PROJECTILE_IMPACT);
        ActorCollisions[object->part.rotation.pad].offset.flags &=
            ~(COLLISION_WEAPON | COLLISION_PAIRED_IMPACT);
        SetModelPartCollision(&object->part, 0);
        slot->handler = ITEM_HANDLER_EMBEDDED_ARROW;
        object->ticks = 0;
        object->part.coord.flg = 0;
        DrawItem(slot);
        return;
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
    if (ActorCollisions[object->part.rotation.pad].position.pad) {
        NextModelCollision(0, 0);
        while ((collision = (short)NextModelCollision(&object->part, -1)) >= 0) {
            flags = ActorCollisions[collision].offset.flags;
            if (flags & COLLISION_BODY) {
                PlayActorSound((VECTOR *)object->part.coord.coord.t, ACTOR_SOUND_PROJECTILE_BODY_HIT);
                object->part.coord.super = &ActorCollisions[collision].part->coord;
                TransposeMatrix(&object->part.coord.super->workm, &inverse);
                up.vy = object->part.coord.coord.t[1];
                object->part.coord.coord.m[0][0] = -along.vx;
                object->part.coord.coord.m[1][0] = -along.vy;
                object->part.coord.coord.m[2][0] = -along.vz;
                object->part.coord.coord.m[0][2] = -backward.vx;
                object->part.coord.coord.m[1][2] = -backward.vy;
                object->part.coord.coord.m[2][2] = -backward.vz;
                GsMulCoord2(&inverse, &object->part.coord.coord);
                object->part.coord.coord.t[0] = 0;
                object->part.coord.coord.t[1] = ClampInt(-512, 512,
                    up.vy - object->part.coord.super->workm.t[1]);
                object->part.coord.coord.t[2] = -200;
                ActorCollisions[object->part.rotation.pad].offset.flags &= ~COLLISION_WEAPON;
                SetModelPartCollision(&object->part, 0);
                slot->handler = ITEM_HANDLER_EMBEDDED_ARROW;
                object->model_rotation.vy = 2048;
                object->ticks = 0;
            } else if (flags & COLLISION_WEAPON) {
                if (((flags & COLLISION_PAIRED_IMPACT) && object->part.rotation.pad < collision) ||
                    !(flags & COLLISION_OBJECT)) {
                    setVector(&along, object->part.coord.coord.t[0],
                        object->part.coord.coord.t[1], object->part.coord.coord.t[2]);
                    SpawnImpactParticles(&along, &object->velocity);
                    PlayActorSound((VECTOR *)object->part.coord.coord.t, ACTOR_SOUND_WEAPON_CLASH);
                }
                SetModelPartCollision(&object->part, 0);
                RemoveItem(slot);
            } else if (!(flags & COLLISION_NON_SOLID)) {
                object->state = 0;
            }
        }
    }
}
