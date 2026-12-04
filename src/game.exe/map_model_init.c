#include "map_model.h"

void *memset(void *destination, int value, unsigned int size);

void InitMapModel(ModelInstance *model, ModelHeader *header)
{
    ModelPartHeader *data;
    ModelPart *part;
    memset(model, 0, sizeof(*model));
    model->header = header;
    header->relocated |= MODEL_HEADER_RELOCATED;
    model->header->faces = (ModelFace *)((char *)header + (unsigned int)model->header->faces);
    data = model->header->parts;
    data->vertices = (SVECTOR *)((char *)header + (unsigned int)data->vertices);
    InitModelPart(0, &model->root);
    part = &model->parts[0];
    model->root.rotation.pad = -1;
    part->rotation.pad = -1;
    InitModelPart(&model->root.coord, part);
    part->coord.coord.t[0] = data->x;
    part->coord.coord.t[1] = data->y;
    part->coord.coord.t[2] = data->z;
    UpdateModelPart(part);
    model->root.rotation.pad = model->parts[0].coord.coord.t[1];
}

void RebaseMapModel(ModelInstance *model, ModelHeader *header, void *previous)
{
    ModelPartHeader *data;
    ModelPart *part;
    int x = model->root.coord.coord.t[0];
    int y = model->root.coord.coord.t[1];
    int z = model->root.coord.coord.t[2];
    memset(model, 0, sizeof(*model));
    model->header = header;
    header->relocated |= MODEL_HEADER_RELOCATED;
    model->header->faces = (ModelFace *)((char *)header + ((char *)model->header->faces - (char *)previous));
    model->header->parts[0].vertices = (SVECTOR *)((char *)header + ((char *)model->header->parts[0].vertices - (char *)previous));
    data = model->header->parts;
    InitModelPart(0, &model->root);
    part = &model->parts[0];
    model->root.rotation.pad = -1;
    part->rotation.pad = -1;
    InitModelPart(&model->root.coord, part);
    part->coord.coord.t[0] = data->x;
    part->coord.coord.t[1] = data->y;
    part->coord.coord.t[2] = data->z;
    UpdateModelPart(part);
    model->root.coord.coord.t[0] = x;
    model->root.coord.coord.t[1] = y;
    model->root.coord.coord.t[2] = z;
    model->root.rotation.pad = model->parts[0].coord.coord.t[1];
}
