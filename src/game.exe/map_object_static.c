#include "actor_control.h"
#include "camera.h"
#include "map_model.h"
#include "model_draw.h"

int abs(int value);

#define Maximum3(x, y, z) ((x) > (y) ? ((x) > (z) ? (x) : (z)) : ((y) > (z) ? (y) : (z)))

void DrawStaticMapObjects(int distance)
{
    int view_x, view_y, view_z;
    short i = 0;
    int x, y, z, range, product;
    MapStaticObject *object;

    view_x = (CameraReferenceView.vrx - CameraReferenceView.vpx) / 100;
    view_y = CameraReferenceView.vry - CameraReferenceView.vpy;
    view_z = (CameraReferenceView.vrz - CameraReferenceView.vpz) / 100;
    for (; i < MapStaticObjectCount; i++) {
        object = &MapStaticObjects[i];
        ModelDrawMode = MODEL_DRAW_FADED;
        if ((short)object->kind < 0) {
            if (MapAlternateLayout == 0) {
                x = object->position.vx - CameraActor->position->vx;
                y = object->position.vy - CameraActor->position->vy;
                z = object->position.vz - CameraActor->position->vz;
            } else {
                x = object->position.vx - CameraReferenceView.vrx;
                y = object->position.vy - CameraReferenceView.vry;
                z = object->position.vz - CameraReferenceView.vrz;
            }
            range = Maximum3(abs(x), abs(y), abs(z));
            if (range <= (distance * 3 >> 2)) {
                if ((object->kind & 0x7fff) == 16)
                    UpdateMapObjectSound(&object->position, 16, &object->phase);
                else if ((object->kind & 0x7fff) == 17)
                    UpdateMapObjectSound(&object->position, 17, &object->phase);
                else {
                    if (view_y > 1500) {
                        if (CameraReferenceView.vpy > object->position.vy)
                            continue;
                    } else if (view_y < -1500 &&
                               !(abs(y) < 2200 && abs(x) < 500 && abs(z) < 500)) {
                        if (CameraReferenceView.vpy < object->position.vy)
                            continue;
                    }
                    x = (object->position.vx - CameraReferenceView.vpx) / 100;
                    y = (object->position.vy - CameraReferenceView.vpy) / 100;
                    z = (object->position.vz - CameraReferenceView.vpz) / 100;
                    product = GetMapVectorLength(x, y, z) *
                        GetMapVectorLength(view_x, view_y / 100, view_z);
                    if (product == 0)
                        product = 1;
                    if ((x * view_x + y * (view_y / 100) + z * view_z) * 10 / product > 6) {
                        if ((object->kind & 0x7fff) == 0)
                            DrawMapObjectFlame(&object->position, 0, 4096, &object->phase);
                        else if ((object->kind & 0x7fff) == 1)
                            DrawMapObjectFlame(&object->position, 1, 4096, &object->phase);
                        else if ((object->kind & 0x7fff) == 2)
                            DrawMapObjectFlame(&object->position, 1, 8192, &object->phase);
                        else if ((object->kind & 0x7fff) == 3 || (object->kind & 0x7fff) == 5)
                            DrawMapObjectAnimation(&object->position, &object->phase,
                                                   object->kind & 0x7fff);
                        else if ((object->kind & 0x7fff) == 4)
                            DrawMapObjectSprite(&object->position, &object->phase);
                        else if ((object->kind & 0x7fff) == 6)
                            DrawMapObjectFlame(&object->position, 0, 1536, &object->phase);
                    }
                }
            }
        } else {
            if (MapAlternateLayout == 0) {
                x = object->position.vx - CameraActor->position->vx;
                y = object->position.vy - CameraActor->position->vy;
                z = object->position.vz - CameraActor->position->vz;
            } else {
                x = object->position.vx - CameraReferenceView.vrx;
                y = object->position.vy - CameraReferenceView.vry;
                z = object->position.vz - CameraReferenceView.vrz;
            }
            if ((int)MapObjectModels[(short)object->kind]->header->signature >= 700)
                ModelDrawMode |= MODEL_DRAW_SKIP_OBJECT_CHECKS;
            else {
                if (view_y > 1500) {
                    if (CameraReferenceView.vpy > object->position.vy)
                        continue;
                } else if (view_y < -1500 &&
                           !(abs(y) < 2200 && abs(x) < 1500 && abs(z) < 1500)) {
                    if (CameraReferenceView.vpy < object->position.vy)
                        continue;
                }
            }
            range = Maximum3(abs(x), abs(y), abs(z));
            if (range <= (distance * 3 >> 2) &&
                (range <= 3000 || IsMapObjectOnScreen(
                    object->position.vx - CameraReferenceView.vpx,
                    object->position.vy - MapObjectModels[(short)object->kind]->header->signature -
                        CameraReferenceView.vpy,
                    object->position.vz - CameraReferenceView.vpz))) {
                MapObjectModels[(short)object->kind]->parts[0].coord.coord.t[0] = object->position.vx;
                MapObjectModels[(short)object->kind]->parts[0].coord.coord.t[1] = object->position.vy;
                MapObjectModels[(short)object->kind]->parts[0].coord.coord.t[2] = object->position.vz;
                MapObjectModels[(short)object->kind]->parts[0].rotation.vx = object->phase;
                MapObjectModels[(short)object->kind]->parts[0].rotation.vy = object->yaw;
                MapObjectModels[(short)object->kind]->parts[0].rotation.vz = 0;
                MapObjectModels[(short)object->kind]->root.coord.flg = 0;
                ModelDrawMode |= MODEL_DRAW_SKIP_OBJECT_CHECKS;
                UpdateModelPart(&MapObjectModels[(short)object->kind]->parts[0]);
                DrawModelInstance(MapObjectModels[(short)object->kind]);
            }
        }
    }
}
