#include "actor_control.h"
#include "camera.h"
#include "map_object.h"
#include "model_draw.h"
#include "map_object_draw.h"


void DrawStaticMapObjects(int distance)
{
    int view_y;
    short i = 0;
    int x, y, z, range;
    MapStaticObject *object;

    view_y = CameraReferenceView.vry - CameraReferenceView.vpy;
    for (; i < MapStaticObjectCount; i++) {
        object = &MapStaticObjects[i];
        ModelDrawMode = MODEL_DRAW_FADED;
        if ((short)object->kind < 0)
            continue;
        y = object->position.vy - CameraActor->position->vy;
        if ((int)TrialMapObjectModels[(short)object->kind]->header->signature >= MAP_OBJECT_FULL_RANGE_HEIGHT) {
            ModelDrawMode |= MODEL_DRAW_SKIP_OBJECT_CHECKS;
            x = object->position.vx - CameraActor->position->vx;
            z = object->position.vz - CameraActor->position->vz;
            range = GetMapObjectAxisRange(x, y, z);
            if (range > distance)
                continue;
        } else {
            if ((int)TrialMapObjectModels[(short)object->kind]->header->signature >= MAP_OBJECT_TALL_HEIGHT)
                ModelDrawMode |= MODEL_DRAW_SKIP_OBJECT_CHECKS;
            else {
                if (view_y > MAP_OBJECT_VIEW_Y_LIMIT) {
                    if (CameraReferenceView.vpy > object->position.vy)
                        continue;
                } else if (view_y < -MAP_OBJECT_VIEW_Y_LIMIT) {
                    if (CameraReferenceView.vpy < object->position.vy)
                        continue;
                }
            }
            x = object->position.vx - CameraActor->position->vx;
            z = object->position.vz - CameraActor->position->vz;
            range = GetMapObjectAxisRange(x, y, z);
            if (range > distance * 3 / 4)
                continue;
            if (range > MAP_OBJECT_SCREEN_NEAR_RANGE) {
                ModelHeader *header;
                short relative_x;

                relative_x = object->position.vx - CameraReferenceView.vpx;
                header = TrialMapObjectModels[(short)object->kind]->header;
                /* Static object headers use their first word as a culling height. */
                if (!IsMapObjectOnScreen(
                    relative_x,
                    object->position.vy - header->signature - CameraReferenceView.vpy,
                    object->position.vz - CameraReferenceView.vpz))
                    continue;
            }
        }
        TrialMapObjectModels[(short)object->kind]->parts[0].coord.coord.t[0] = object->position.vx;
        TrialMapObjectModels[(short)object->kind]->parts[0].coord.coord.t[1] = object->position.vy;
        TrialMapObjectModels[(short)object->kind]->parts[0].coord.coord.t[2] = object->position.vz;
        TrialMapObjectModels[(short)object->kind]->parts[0].rotation.vy = object->yaw;
        TrialMapObjectModels[(short)object->kind]->parts[0].rotation.vz = 0;
        TrialMapObjectModels[(short)object->kind]->root.coord.flg = 0;
        UpdateModelPart(&TrialMapObjectModels[(short)object->kind]->parts[0]);
        DrawModelInstance(TrialMapObjectModels[(short)object->kind]);
    }
}
