#include "actor_ai.h"
#include "actor_control.h"
#include "item.h"

void ControlKunai(ItemSlot *slot)
{
    VECTOR direction;
    TrailPoint point;
    ScreenPoint screen[3];
    /* Three-slot projection workspace; the call repeats the right endpoint. */
    SVECTOR trail_vertices[3];
    ItemObject *object = &slot->object;
    int speed = object->state;
    int result, depth;
    int collision;
    unsigned short flags;

    setVector(&direction, -object->velocity.vx, -object->velocity.vy, -object->velocity.vz);
    result = UpdateItemScaledMotion(object);
    if (result < 0) {
        SetModelPartCollision(&object->part, 0);
        RemoveItem(slot);
        return;
    }
    if (object->state > 150)
        object->state--;
    else if (object->state) {
        object->velocity.pad += 2;
        object->state--;
    } else
        object->velocity.pad += 16;
    if (object->state && object->trail) {
        SetEffectTransform((VECTOR *)object->part.coord.coord.t, 0);
        setVector(&trail_vertices[0], object->velocity.vz >> 6, 0, -object->velocity.vx >> 6);
        setVector(&trail_vertices[1], -object->velocity.vz >> 6, 0, object->velocity.vx >> 6);
        depth = RotTransPers3(&trail_vertices[1], &trail_vertices[0], &trail_vertices[0],
            (long *)&screen[1], (long *)&screen[2], (long *)&screen[0], 0, 0) >> 2;
        if (depth < 1024) {
            point.x0 = screen[0].x;
            point.y0 = screen[0].y;
            point.x1 = screen[1].x;
            point.y1 = screen[1].y;
            point.depth = depth;
            UpdateWeaponTrail(object->trail, &point);
        } else if (object->trail) {
            UpdateWeaponTrail(object->trail, 0);
            object->trail = 0;
        }
    }
    if (!object->state && speed) {
        SpawnImpactParticles((VECTOR *)object->part.coord.coord.t, &direction);
        PlayActorSound((VECTOR *)object->part.coord.coord.t, ACTOR_SOUND_PROJECTILE_IMPACT);
        if (object->owner == PlayerActor)
            SetActorAlertPosition(ACTOR_ALERT_HALF_DURATION, (VECTOR *)object->part.coord.coord.t);
        if (object->trail) {
            UpdateWeaponTrail(object->trail, 0);
            object->trail = 0;
        }
    }
    if (result) {
        SetModelPartCollision(&object->part, 0);
        if (object->trail) {
            UpdateWeaponTrail(object->trail, 0);
            object->trail = 0;
        }
        RemoveItem(slot);
        return;
    }
    object->part.coord.flg = 0;
    DrawItem(slot);
    if (ActorCollisions[object->part.rotation.pad].position.pad) {
        NextModelCollision(0, 0);
        while ((collision = (short)NextModelCollision(&object->part, -1)) >= 0) {
            flags = ActorCollisions[collision].offset.flags;
            if (flags & COLLISION_BODY) {
                if (ActorCollisions[collision].owner != object->owner) {
                    PlayActorSound((VECTOR *)object->part.coord.coord.t, ACTOR_SOUND_PROJECTILE_BODY_HIT);
                    SetModelPartCollision(&object->part, 0);
                    if (object->trail)
                        UpdateWeaponTrail(object->trail, 0);
                    RemoveItem(slot);
                }
            } else if (flags & COLLISION_WEAPON) {
                if (((flags & COLLISION_PAIRED_IMPACT) && object->part.rotation.pad < collision) ||
                    !(flags & COLLISION_OBJECT)) {
                    setVector(&direction,
                        (object->part.coord.coord.t[0] + ActorCollisions[collision].part->coord.coord.t[0]) >> 1,
                        (object->part.coord.coord.t[1] + ActorCollisions[collision].part->coord.coord.t[1]) >> 1,
                        (object->part.coord.coord.t[2] + ActorCollisions[collision].part->coord.coord.t[2]) >> 1);
                    SpawnImpactParticles(&direction, &object->velocity);
                    if (object->owner == PlayerActor)
                        SetActorAlertPosition(ACTOR_ALERT_HALF_DURATION,
                            (VECTOR *)object->part.coord.coord.t);
                    PlayActorSound((VECTOR *)object->part.coord.coord.t, ACTOR_SOUND_WEAPON_CLASH);
                }
                SetModelPartCollision(&object->part, 0);
                if (object->trail)
                    UpdateWeaponTrail(object->trail, 0);
                RemoveItem(slot);
            } else if (flags & COLLISION_OBJECT) {
                if (flags & COLLISION_NON_SOLID)
                    continue;
                if (object->state) {
                    SpawnImpactParticles((VECTOR *)object->part.coord.coord.t, &object->velocity);
                    if (object->owner == PlayerActor)
                        SetActorAlertPosition(ACTOR_ALERT_HALF_DURATION,
                            (VECTOR *)object->part.coord.coord.t);
                    PlayActorSound((VECTOR *)object->part.coord.coord.t, ACTOR_SOUND_PROJECTILE_IMPACT);
                }
                object->state = 0;
            }
        }
    }
}
