#include "item.h"
#include "model_draw.h"

void ControlPoisonDart(ItemSlot *slot)
{
    TrailPoint point;
    ScreenPoint screen[3];
    /* Three-slot projection workspace; the call repeats the right endpoint. */
    SVECTOR trail_vertices[3];
    ItemObject *object = &slot->object;
    int result, depth, collision;

    result = UpdateItemMotion(object);
    if (result < 0) {
        SetModelPartCollision(&object->part, 0);
        RemoveItem(slot);
        return;
    }
    object->ticks += 700;
    if (result || !object->state || object->ticks > ModelDepthLimit << 4) {
        SetModelPartCollision(&object->part, 0);
        if (object->trail)
            UpdateWeaponTrail(object->trail, 0);
        RemoveItem(slot);
        return;
    }
    object->part.coord.flg = 0;
    if (object->state && object->trail) {
        SetEffectTransform((VECTOR *)object->part.coord.coord.t, 0);
        setVector(&trail_vertices[0], object->velocity.vz >> 4, 0, -object->velocity.vx >> 4);
        setVector(&trail_vertices[1], -object->velocity.vz >> 4, 0, object->velocity.vx >> 4);
        depth = RotTransPers3(&trail_vertices[1], &trail_vertices[0], &trail_vertices[0],
            (long *)&screen[1], (long *)&screen[2], (long *)&screen[0], 0, 0) >> 2;
        if (depth < 1024) {
            point.x0 = screen[0].x;
            point.y0 = screen[0].y;
            point.x1 = screen[1].x;
            point.y1 = screen[1].y;
            point.depth = depth;
            UpdateWeaponTrail(object->trail, &point);
        } else {
            UpdateWeaponTrail(object->trail, 0);
            object->trail = 0;
        }
    }
    if (ActorCollisions[object->part.rotation.pad].position.pad) {
        NextModelCollision(0, 0);
        while ((collision = (short)NextModelCollision(&object->part, -1)) >= 0) {
            if (ActorCollisions[collision].owner != object->owner &&
                    !(ActorCollisions[collision].offset.flags & COLLISION_NON_SOLID)) {
                SetModelPartCollision(&object->part, 0);
                if (object->trail)
                    UpdateWeaponTrail(object->trail, 0);
                RemoveItem(slot);
            }
        }
    }
}
