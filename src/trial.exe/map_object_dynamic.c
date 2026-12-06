#include "actor_control.h"
#include "camera.h"
#include "map_model.h"
#include "model_draw.h"
#include "trial_map.h"

int abs(int value);

#define Maximum3(x, y, z) ((x) > (y) ? ((x) > (z) ? (x) : (z)) : ((y) > (z) ? (y) : (z)))

void DrawDynamicMapObjects(int distance)
{
    short i = 0;
    int view_y, x, y, z, range;
    MapDynamicObject *object;
    VECTOR flame_position;

    view_y = CameraReferenceView.vry - CameraReferenceView.vpy;
    for (; i < MapDynamicObjectCount; i++) {
        object = &MapDynamicObjects[i];
        if ((unsigned short)object->kind - (unsigned int)MAP_OBJECT_BREAKING_FLOOR < 2)
            ModelDrawMode = MODEL_DRAW_TERRAIN_OPAQUE;
        else
            ModelDrawMode = MODEL_DRAW_FADED;
        y = object->position.vy - CameraActor->position->vy;
        if (object->kind > MAP_OBJECT_ROLLING && object->kind != MAP_OBJECT_FLAME && object->action != 0)
            object->state++;
        if (object->model < 0) {
            UnregisterMapObjectCollision(i);
            continue;
        }
        if ((int)TrialMapObjectModels[object->model]->header->signature >= 700)
            ModelDrawMode |= MODEL_DRAW_SKIP_OBJECT_CHECKS;
        else {
            if (view_y > 1500) {
                if (CameraReferenceView.vpy > object->position.vy) {
                    UnregisterMapObjectCollision(i);
                    continue;
                }
            } else if (view_y < -1500) {
                if (CameraReferenceView.vpy < object->position.vy) {
                    UnregisterMapObjectCollision(i);
                    continue;
                }
            }
        }
        x = object->position.vx - CameraActor->position->vx;
        z = object->position.vz - CameraActor->position->vz;
        range = Maximum3(abs(x), abs(y), abs(z));
        if (range > distance * 3 / 4) {
            UnregisterMapObjectCollision(i);
            continue;
        }
        if (range > 3000 && !IsMapObjectOnScreen(
                object->position.vx - CameraReferenceView.vpx,
                object->position.vy - TrialMapObjectModels[object->model]->header->signature -
                    CameraReferenceView.vpy,
                object->position.vz - CameraReferenceView.vpz)) {
            UnregisterMapObjectCollision(i);
            continue;
        }
        if (object->model < 0) {
            UnregisterMapObjectCollision(i);
        } else {
            if (object->kind != MAP_OBJECT_NONINTERACTIVE)
                RegisterMapObjectCollision(i);
            if (object->kind == MAP_OBJECT_CUTTABLE && object->action != 0)
                DrawBreakingMapObject(object);
            else {
                TrialMapObjectModels[object->model]->parts[0].coord.coord.t[0] = object->position.vx;
                TrialMapObjectModels[object->model]->parts[0].coord.coord.t[1] = object->position.vy;
                TrialMapObjectModels[object->model]->parts[0].coord.coord.t[2] = object->position.vz;
                TrialMapObjectModels[object->model]->parts[0].rotation.vx = 0;
                TrialMapObjectModels[object->model]->parts[0].rotation.vy = object->yaw;
                TrialMapObjectModels[object->model]->parts[0].rotation.vz = 0;
                TrialMapObjectModels[object->model]->root.coord.flg = 0;
                UpdateModelPart(&TrialMapObjectModels[object->model]->parts[0]);
                DrawModelInstance(TrialMapObjectModels[object->model]);
                if (object->kind == MAP_OBJECT_FLAME) {
                    flame_position = *(VECTOR *)object->part.coord.coord.t;
                    /* Trial stores the placement/flame variant in the campaign cell field. */
                    if (object->cell == TRIAL_OBJECT_HIGH_FLAME)
                        flame_position.vy = object->position.vy - 2150;
                    else if (object->cell == TRIAL_OBJECT_LARGE_FLAME)
                        flame_position.vy = object->position.vy - 900;
                    else if (object->cell == TRIAL_OBJECT_FLAME)
                        flame_position.vy = object->position.vy - 1150;
                    else if (object->cell == TRIAL_OBJECT_DIRECTIONAL_FLAME) {
                        flame_position.vy = object->position.vy - 500;
                        if (object->yaw == 0)
                            flame_position.vz -= 500;
                        else if (object->yaw == 1024)
                            flame_position.vx -= 500;
                        else if (object->yaw == 2048)
                            flame_position.vz += 500;
                        else
                            flame_position.vx += 500;
                    }
                    DrawMapObjectFlame(&flame_position, object->cell, 1024, &object->state);
                }
            }
        }
    }
}
