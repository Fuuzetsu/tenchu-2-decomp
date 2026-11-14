#include "model.h"
#include "memory.h"

void *memset(void *target, int value, unsigned int bytes);

ModelPart *InitModelPart(GsCOORDINATE2 *parent, ModelPart *part)
{
    if (part == 0)
    {
        part = valloc(sizeof(ModelPart));
        memset(part, 0, sizeof(ModelPart));
    }
    GsInitCoordinate2(parent, &part->coord);
    UpdateModelPart(part);
    return part;
}

void UpdateModelPart(ModelPart *part)
{
    RotMatrixYXZ(&part->rotation, &part->coord.coord);
    part->coord.flg = 0;
}

void UpdateModelPartZYX(ModelPart *part)
{
    RotMatrixZYX(&part->rotation, &part->coord.coord);
    part->coord.flg = 0;
}
