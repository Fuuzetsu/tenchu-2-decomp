#include "model.h"
#include "memory.h"

void *memset(void *target, int value, unsigned int bytes);

ModelInstance *CreateModelInstance(ModelHeader *header)
{
    ModelInstance *model;
    ModelPartHeader *parts;
    ModelPart *part;
    short index, size;
    unsigned int base = (unsigned int)header;

    if (header->relocated == 0)
    {
        header->relocated |= MODEL_HEADER_RELOCATED;
        header->faces = (void *)(base + (unsigned int)header->faces);
        for (index = 0, parts = header->parts; index < header->part_count; index++)
            parts[index].vertices =
                (SVECTOR *)(base + (unsigned int)parts[index].vertices);
        if (ModelColorTables[MODEL_COLOR_OBJECTS][0] == MODEL_COLOR_UNINITIALIZED)
        {
            SetModelColors(MODEL_COLOR_OBJECTS, 0);
            SetModelColors(MODEL_COLOR_WORLD, 0);
        }
    }
    parts = header->parts;
    /* Allocation size retains its original signed-halfword truncation. */
    size = sizeof(ModelInstance) + (header->part_count - 1) * sizeof(ModelPart);
    model = valloc(size);
    memset(model, 0, size);
    model->header = header;
    InitModelPart(0, &model->root);
    model->root.rotation.pad = -1;
    for (index = 0; index < model->header->part_count; index++)
    {
        part = &model->parts[index];
        part->rotation.pad = -1;
        InitModelPart(parts[index].parent == MODEL_PARENT_ROOT ? &model->root.coord
                     : &model->parts[parts[index].parent].coord, part);
        part->coord.coord.t[0] = parts[index].x;
        part->coord.coord.t[1] = parts[index].y;
        part->coord.coord.t[2] = parts[index].z;
        UpdateModelPart(part);
    }
    model->root.rotation.pad = model->parts[0].coord.coord.t[1];
    return model;
}
