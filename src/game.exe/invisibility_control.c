#include "actor_control.h"
#include "item.h"

static inline void StoreInvisibilityCorner(ItemObject *object, VECTOR *position,
                                           SVECTOR *corner)
{
    setVector(corner,
        position->vx - object->owner->position->vx,
        position->vy - object->owner->position->vy,
        position->vz - object->owner->position->vz);
}

void ControlInvisibility(ItemSlot *slot)
{
    TrailPoint point;
    ScreenPoint screen[4];
    SVECTOR corners[4];
    POLY_GT4 quad;
    ItemObject *object = &slot->object;
    ModelInstance *model;
    ModelFace *face;
    VECTOR *position;
    int i, depth;

    if (!ConcealmentMode || object->ticks++ > 900) {
        model = object->owner->model;
        face = model->header->faces;
        for (i = 0; i < model->header->face_count; i++)
            face[i].texture_page &= 0xff9f;
        if (object->trail)
            UpdateWeaponTrail(object->trail, 0);
        RemoveItem(slot);
        ConcealmentMode = CONCEALMENT_NONE;
        /* Retail continues through the trail and tick tests after removal. */
    }
    if (object->ticks == 70) {
        if (object->trail) {
            UpdateWeaponTrail(object->trail, 0);
            object->trail = 0;
        }
    } else if (object->ticks < 70) {
        SetEffectTransform(object->owner->position, 0);
        position = GetModelWorldPoint(&object->owner->model->parts[11].coord, 0);
        StoreInvisibilityCorner(object, position, &corners[0]);
        position = GetModelWorldPoint(&object->owner->model->parts[5].coord, 0);
        StoreInvisibilityCorner(object, position, &corners[1]);
        position = GetModelWorldPoint(&object->owner->model->parts[14].coord, 0);
        StoreInvisibilityCorner(object, position, &corners[2]);
        position = GetModelWorldPoint(&object->owner->model->parts[8].coord, 0);
        StoreInvisibilityCorner(object, position, &corners[3]);
        SetEffectTransform(object->owner->position, 0);
        depth = RotTransPers4(&corners[1], &corners[2], &corners[3], &corners[0],
            (long *)&screen[1], (long *)&screen[2], (long *)&screen[3], (long *)&screen[0], 0, 0) >> 2;
        point.x0 = screen[0].x;
        point.y0 = screen[0].y;
        point.x1 = screen[1].x;
        point.y1 = screen[1].y;
        point.depth = depth;
        UpdateWeaponTrail(object->trail, &point);
        quad = WeaponTrailQuad;
        *(long *)&quad.x0 = *(long *)&screen[0];
        *(long *)&quad.x1 = *(long *)&screen[1];
        *(long *)&quad.x2 = *(long *)&screen[2];
        *(long *)&quad.x3 = *(long *)&screen[3];
        DrawTexturedQuad(&quad, depth >> 1, 1);
    }
    if (object->ticks == 60) {
        model = object->owner->model;
        face = model->header->faces;
        for (i = 0; i < model->header->face_count; i++)
            face[i].texture_page |= MODEL_FACE_BLEND_MASK;
        ConcealmentMode = CONCEALMENT_INVISIBLE;
    }
}
