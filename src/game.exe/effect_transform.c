#include "effect.h"
#include "model_draw.h"

void *memset(void *target, int value, unsigned int bytes);

void SetEffectTransform(VECTOR *position, GsCOORDINATE2 *parent)
{
    ModelPart part;
    MATRIX matrix;

    memset(&part, 0, sizeof(part));
    part.coord.super = parent;
    part.coord.coord.t[0] = position->vx;
    part.coord.coord.t[1] = position->vy;
    part.coord.coord.t[2] = position->vz;
    UpdateModelPart(&part);
    GsGetLs(&part.coord, &matrix);
    GsSetLsMatrix(&matrix);
}

void SetRotatedEffectTransform(VECTOR *position, SVECTOR *rotation, GsCOORDINATE2 *parent)
{
    ModelPart part;
    MATRIX matrix;

    memset(&part, 0, sizeof(part));
    part.coord.super = parent;
    part.coord.coord.t[0] = position->vx;
    part.coord.coord.t[1] = position->vy;
    part.coord.coord.t[2] = position->vz;
    part.rotation.vx = rotation->vx;
    part.rotation.vy = rotation->vy;
    part.rotation.vz = rotation->vz;
    UpdateModelPart(&part);
    GsGetLs(&part.coord, &matrix);
    GsSetLsMatrix(&matrix);
}
