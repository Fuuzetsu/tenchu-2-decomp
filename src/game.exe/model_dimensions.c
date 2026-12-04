#include "model.h"
#include "model_draw.h"

int abs(int value);

/* Bounds of accumulated joint origins, not mesh vertices or the current pose. */
SVECTOR *GetModelDimensions(ModelInstance *model)
{
    ModelPartHeader *part;
    SVECTOR position;
    short index;

    ModelDimensions = ProjectionOrigin;
    for (index = 0; index < model->header->part_count; index++)
    {
        part = &model->header->parts[index];
        position = *(SVECTOR *)part;
        while (part->parent >= 0)
        {
            part = &model->header->parts[part->parent];
            position.vx += part->x;
            position.vy += part->y;
            position.vz += part->z;
        }
        position.vx = abs(position.vx);
        if (ModelDimensions.vx < position.vx)
            ModelDimensions.vx = position.vx;
        position.vz = abs(position.vz);
        if (ModelDimensions.vz < position.vz)
            ModelDimensions.vz = position.vz;
        position.vy = -position.vy;
        if (ModelDimensions.vy < position.vy)
            ModelDimensions.vy = position.vy;
    }
    return &ModelDimensions;
}
