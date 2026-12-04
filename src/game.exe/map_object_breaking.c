#include "actor.h"
#include "map_object.h"
#include "model_draw.h"

void DrawBreakingMapObject(MapDynamicObject *object)
{
    ModelInstance *model;
    short displacement;
    int height;

    if (object->state == 1) {
        object->breakage.remnant = CreateMapObjectRemnant(object);
        MapObjectModels[object->model]->parts[0].coord.coord.t[0] = object->position.vx;
        MapObjectModels[object->model]->parts[0].coord.coord.t[1] = object->position.vy;
        MapObjectModels[object->model]->parts[0].coord.coord.t[2] = object->position.vz;
        MapObjectModels[object->model]->parts[0].rotation.vx = 0;
        MapObjectModels[object->model]->parts[0].rotation.vy = object->yaw;
        MapObjectModels[object->model]->parts[0].rotation.vz = 0;
        MapObjectModels[object->model]->root.coord.flg = 0;
        UpdateModelPart(&MapObjectModels[object->model]->parts[0]);
        DrawModelInstance(MapObjectModels[object->model]);
    } else if (object->state > 80) {
        FreeMapObjectRemnant(object->breakage.remnant);
        object->state = 0;
        object->action = 0;
        object->kind = MAP_OBJECT_NONINTERACTIVE;
        object->model = MAP_OBJECT_NO_MODEL;
    } else {
        if (object->state == 30)
            PlayActorSound(&object->position, 0x2d);
        model = MapObjectModels[object->model];
        model->parts[0].rotation.vx = 0;
        model->parts[0].rotation.vy = object->breakage.remnant->header->signature;
        if (object->state < 15) {
            model->parts[0].coord.coord.t[2] = object->position.vz -
                (-rcos(object->breakage.remnant->header->signature + 1024) *
                 object->state * 10 >> 12);
            model->parts[0].coord.coord.t[0] = object->position.vx -
                (-rsin(object->breakage.remnant->header->signature + 1024) *
                 object->state * 10 >> 12);
        } else {
            model->parts[0].coord.coord.t[2] = object->position.vz -
                (-rcos(object->breakage.remnant->header->signature + 1024) * 150 >> 12);
            model->parts[0].coord.coord.t[0] = object->position.vx -
                (-rsin(object->breakage.remnant->header->signature + 1024) * 150 >> 12);
        }
        if (object->state >= 31)
            model->parts[0].coord.coord.t[1] = object->position.vy;
        else if (object->state >= 10) {
            displacement = (object->state - 10) * (object->state + 40);
            if (displacement > 1000)
                displacement = 1000;
            height = displacement - 1000;
            model->parts[0].coord.coord.t[1] = object->position.vy + height;
        } else
            model->parts[0].coord.coord.t[1] = object->position.vy - 1000;
        if (object->state >= 61)
            model->parts[0].rotation.vz = 1024;
        else if (object->state >= 20) {
            displacement = (object->state - 20) * ((object->state - 20) / 2 + 5);
            if (displacement > 1024)
                displacement = 1024;
            model->parts[0].rotation.vz = displacement;
        } else
            model->parts[0].rotation.vz = 0;
        model->root.coord.flg = 0;
        UpdateModelPart(&model->parts[0]);
        DrawModelInstance(object->breakage.remnant);
        DrawModelInstance(model);
    }
}
