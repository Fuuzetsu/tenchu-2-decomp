#include "actor_control.h"
#include "camera.h"
#include "map_model.h"
#include "model_draw.h"
#include "map_object_draw.h"


void DrawDynamicMapObjects(int distance)
{
    VECTOR flame_position;
    short i = 0;
    int view_y, x, y, z, range;
    MapDynamicObject *object;

    view_y = CameraReferenceView.vry - CameraReferenceView.vpy;
    for (; i < MapDynamicObjectCount; i++) {
        object = &MapDynamicObjects[i];
        ModelDrawMode = MODEL_DRAW_FADED;
        if ((unsigned short)object->kind - (unsigned int)MAP_OBJECT_BREAKING_FLOOR < 2)
            ModelDrawMode = MODEL_DRAW_TERRAIN_OPAQUE;
        if (MapAlternateLayout == 0) {
            x = object->position.vx - CameraActor->position->vx;
            y = object->position.vy - CameraActor->position->vy;
            z = object->position.vz - CameraActor->position->vz;
        } else {
            x = object->position.vx - CameraReferenceView.vrx;
            y = object->position.vy - CameraReferenceView.vry;
            z = object->position.vz - CameraReferenceView.vrz;
        }
        if (object->kind > MAP_OBJECT_ROLLING && object->kind != MAP_OBJECT_FLAME && object->action != 0)
            object->state++;
        if (object->model < 0)
            goto hidden;
        if ((int)MapObjectModels[object->model]->header->signature >= MAP_OBJECT_TALL_HEIGHT)
            ModelDrawMode |= MODEL_DRAW_SKIP_OBJECT_CHECKS;
        else {
            if (view_y > MAP_OBJECT_VIEW_Y_LIMIT) {
                if (CameraReferenceView.vpy > object->position.vy) {
                    UnregisterMapObjectCollision(i);
                    continue;
                }
            } else if (view_y < -MAP_OBJECT_VIEW_Y_LIMIT &&
                       !(abs(y) < 2200 && abs(x) < 1500 && abs(z) < 1500)) {
                if (CameraReferenceView.vpy < object->position.vy) {
                    UnregisterMapObjectCollision(i);
                    continue;
                }
            }
        }
        range = GetMapObjectAxisRange(x, y, z);
        if (range > distance * 3 / 4 ||
            (range > MAP_OBJECT_SCREEN_NEAR_RANGE && !IsMapObjectOnScreen(
                object->position.vx - CameraReferenceView.vpx,
                object->position.vy - MapObjectModels[object->model]->header->signature -
                    CameraReferenceView.vpy,
                object->position.vz - CameraReferenceView.vpz)) ||
            object->model < 0 || (MapCellSlots[object->cell] & MAP_CELL_STATUS_MASK)) {
hidden:
            UnregisterMapObjectCollision(i);
        } else {
            if (object->kind != MAP_OBJECT_NONINTERACTIVE && object->kind != 19)
                RegisterMapObjectCollision(i);
            if (object->kind == MAP_OBJECT_CUTTABLE && object->action != 0)
                DrawBreakingMapObject(object);
            else {
                MapObjectModels[object->model]->parts[0].coord.coord.t[0] = object->position.vx;
                MapObjectModels[object->model]->parts[0].coord.coord.t[1] = object->position.vy;
                MapObjectModels[object->model]->parts[0].coord.coord.t[2] = object->position.vz;
                if (object->kind == MAP_OBJECT_ROLLING)
                    MapObjectModels[object->model]->parts[0].rotation.vx = object->position.pad;
                else
                    MapObjectModels[object->model]->parts[0].rotation.vx = 0;
                MapObjectModels[object->model]->parts[0].rotation.vy = object->yaw;
                MapObjectModels[object->model]->parts[0].rotation.vz = 0;
                MapObjectModels[object->model]->root.coord.flg = 0;
                UpdateModelPart(&MapObjectModels[object->model]->parts[0]);
                DrawModelInstance(MapObjectModels[object->model]);
                if (object->kind == MAP_OBJECT_FLAME) {
                    flame_position = *(VECTOR *)object->part.coord.coord.t;
                    flame_position.vy = object->position.vy +
                        MapObjectDimensions[object->model].offset_y * 2 - 150;
                    if (MapObjectDimensions[object->model].offset_y == -500)
                        DrawMapObjectFlame(&flame_position, 0, 1024, &object->state);
                    else if (MapObjectDimensions[object->model].offset_y < 0 &&
                             MapObjectDimensions[object->model].offset_y > -100)
                        DrawMapObjectFlame(&flame_position, 0, 768, &object->state);
                    else if (MapObjectDimensions[object->model].offset_y >= -500) {
                        if (object->position.pad != 0)
                            DrawMapObjectFlame(&flame_position, 0, 1280, &object->state);
                        else
                            DrawMapObjectFlame(&flame_position, 0x8000, 1280, &object->state);
                    } else
                        DrawMapObjectFlame(&flame_position, 0, 1536, &object->state);
                }
            }
        }
    }
}
