#include "actor.h"
#include "map_object.h"
#include "memory.h"

void *memcpy(void *destination, const void *source, unsigned int size);

ModelInstance *CreateMapObjectRemnant(MapDynamicObject *object)
{
    ModelHeader *source;
    ModelInstance *model;
    int i, count;
    short y0, y1, y2, y3;

    source = TrialMapObjectModels[object->model]->header;
    model = valloc(sizeof(ModelInstance));
    model->header = valloc(sizeof(ModelHeader));
    *model->header = *source;
    model->root = TrialMapObjectModels[object->model]->root;
    model->parts[0] = TrialMapObjectModels[object->model]->parts[0];
    model->header->face_count = 3;
    model->header->faces = valloc(3 * sizeof(ModelFace));
    model->header->parts[0].vertices = valloc(source->vertex_count * sizeof(SVECTOR));
    memcpy(model->header->parts[0].vertices, source->parts[0].vertices,
           source->vertex_count * sizeof(SVECTOR));
    for (i = 0; i < source->vertex_count; i++) {
        if (model->header->parts[0].vertices[i].vy == -2000)
            model->header->parts[0].vertices[i].vy = -1000;
    }
    count = 0;
    for (i = 0; i < source->face_count; i++) {
        y0 = source->parts[0].vertices[source->faces[i].vertex_offset[0] >> 3].vy;
        y1 = source->parts[0].vertices[source->faces[i].vertex_offset[1] >> 3].vy;
        y2 = source->parts[0].vertices[source->faces[i].vertex_offset[2] >> 3].vy;
        y3 = source->parts[0].vertices[source->faces[i].vertex_offset[3] >> 3].vy;
        if (y0 == 0 || y1 == 0 || y2 == 0) {
            model->header->faces[count] = source->faces[i];
            if (y0)
                model->header->faces[count].uv[0][1] += 17;
            if (y1)
                model->header->faces[count].uv[1][1] += 17;
            if (y2)
                model->header->faces[count].uv[2][1] += 17;
            if (y3)
                model->header->faces[count].uv[3][1] += 17;
            count++;
        }
        if (count >= 3)
            break;
    }
    setVector((VECTOR *)model->parts[0].coord.coord.t,
              object->position.vx, object->position.vy, object->position.vz);
    setVector(&model->parts[0].rotation, 0, object->yaw, 0);
    model->root.coord.flg = 0;
    UpdateModelPart(&model->parts[0]);
    model->header->signature = object->breakage.attacker->rotation->vy;
    return model;
}

void FreeMapObjectRemnant(ModelInstance *model)
{
    if (model) {
        vfree(model->header->faces);
        vfree(model->header->parts[0].vertices);
        vfree(model->header);
        vfree(model);
    }
}
