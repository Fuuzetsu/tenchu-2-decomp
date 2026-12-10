#include "actor_control.h"
#include "camera.h"
#include "gte_matrix.h"
#include "map_model.h"
#include "model_draw.h"

int abs(int value);

void UpdateMapVisibility(void)
{
    int i, x, y, z, min_x, min_z, max_x, max_z, min_y, max_y;
    int limit, dx, dy, dz, distance;
    short step;
    long camera_x, camera_y, camera_z;
    MapModelSlot *slot;
    MATRIX translation;

    for (i = 0; i < MAP_MODEL_SLOTS; i++) {
        if (MapModelSlots[i].first_page != MAP_MODEL_NO_PAGE)
            MapModelSlots[i].model.header->signature = 0;
    }
    translation.t[0] = translation.t[1] = translation.t[2] = 0;
    LoadGteTranslation(&translation);
    LoadGteRotation(&GsWSMATRIX);
    if (MapAlternateLayout == 0)
        MarkNearbyMapModels(CameraActor->position);
    else
        MarkNearbyMapModels((VECTOR *)&CameraReferenceView.vrx);
    camera_x = CameraReferenceView.vpx;
    camera_z = CameraReferenceView.vpz;
    camera_y = CameraReferenceView.vpy;
    i = ((ratan2(CameraReferenceView.vrx - camera_x,
                         CameraReferenceView.vrz - camera_z) + 0x700) & 0xfff) >> 9;
    if (MapAlternateLayout == 0) {
        max_x = (CameraActor->position->vx / MAP_COORDINATE_SCALE - MapOriginX) >> MAP_CELL_SHIFT;
        max_z = (CameraActor->position->vz / MAP_COORDINATE_SCALE - MapOriginZ) >> MAP_CELL_SHIFT;
        if (ResidentMap == GAME_MAP_GOHDA_CASTLE)
            max_y = (MapOriginY - CameraActor->position->vy / MAP_COORDINATE_SCALE) / MAP_CASTLE_CELL_HEIGHT_UNITS;
        else
            max_y = (MapOriginY - CameraActor->position->vy / MAP_COORDINATE_SCALE) >> MAP_CELL_SHIFT;
    } else {
        max_x = (CameraReferenceView.vrx / MAP_COORDINATE_SCALE - MapOriginX) >> MAP_CELL_SHIFT;
        max_z = (CameraReferenceView.vrz / MAP_COORDINATE_SCALE - MapOriginZ) >> MAP_CELL_SHIFT;
        if (ResidentMap == GAME_MAP_GOHDA_CASTLE)
            max_y = (MapOriginY - CameraReferenceView.vry / MAP_COORDINATE_SCALE) / MAP_CASTLE_CELL_HEIGHT_UNITS;
        else
            max_y = (MapOriginY - CameraReferenceView.vry / MAP_COORDINATE_SCALE) >> MAP_CELL_SHIFT;
    }
    min_x = max_x + MapViewWindows[i & 7].min_x;
    min_z = max_z + MapViewWindows[i & 7].min_z;
    max_x = max_x + MapViewWindows[i & 7].max_x;
    max_z = max_z + MapViewWindows[i & 7].max_z;
    if (min_x < 0) min_x = 0;
    if (min_z < 0) min_z = 0;
    if (max_x >= MapCellsX) max_x = MapCellsX - 1;
    if (max_z >= MapCellsZ) max_z = MapCellsZ - 1;
    MapViewMinX = min_x;
    MapViewMaxX = max_x;
    MapViewMaxZ = max_z;
    MapViewMinZ = min_z;
    if (ResidentMap != GAME_MAP_GOHDA_CASTLE) {
        min_y = max_y - 1;
        max_y++;
        if (ResidentMap == GAME_MAP_DEMON_MOUNTAIN && max_y < 4)
            min_y = 0;
        limit = ModelDepthLimit * 16 + 11400;
    } else {
        if (max_y >= 3) {
            min_y = max_y;
            max_y++;
            if (min_y == 5)
                min_y = 4;
            if (min_y == 4 && MapAlternateLayout == 0 && CameraActor->position->vy > -19000) {
                min_y = 3;
                max_y = 4;
            }
        } else {
            if (MapAlternateLayout == 0 && CameraActor->position->vy < -11800) {
                min_y = 3;
                max_y = 4;
            } else {
                min_y = max_y;
                if (max_y == 1 && CameraActor->position->vy < CameraReferenceView.vpy)
                    min_y = max_y = 0;
            }
        }
        limit = ModelDepthLimit * 16 + 6000;
    }
    MapViewMinY = min_y;
    MapViewMaxY = max_y;
    if (ResidentMap == GAME_MAP_GOHDA_CASTLE)
        MapViewMaxY++;
    if (MapViewMinY < 0)
        MapViewMinY = 0;
    if (MapViewMaxY >= MapCellsY)
        MapViewMaxY = MapCellsY - 1;
    if (min_y < 0)
        min_y = 0;
    /* The loop's strict comparison differs from the published range above. */
    if (max_y > MapCellsY)
        max_y = MapCellsY - 1;
    for (y = min_y; y <= max_y; y++) {
        for (x = min_x * MapPlaneSize; x <= max_x * MapPlaneSize; x += MapPlaneSize) {
            for (z = min_z * MapCellsY; z <= max_z * MapCellsY; z += MapCellsY) {
                i = x + z + y;
                if (i >= 0 && i < MapCellCount && !(MapCellSlots[i] & MAP_CELL_STATUS_MASK)) {
                    if (MapModelSlots[MapCellSlots[i]].first_page != MAP_MODEL_NO_PAGE) {
                        slot = &MapModelSlots[MapCellSlots[i]];
                        if (slot->model.header->signature == 0) {
                            dx = slot->model.root.coord.coord.t[0] - camera_x;
                            dy = slot->model.root.coord.coord.t[1] - camera_y;
                            dz = slot->model.root.coord.coord.t[2] - camera_z;
                            if (abs(dx) <= limit && abs(dy) <= limit && abs(dz) <= limit) {
                                distance = GetMapVectorLength(dx, dy, dz);
                                if (distance <= limit) {
                                    if (distance < 8192) {
                                        MapScreenLimitX = 400;
                                        MapScreenLimitY = 300;
                                    } else if (distance > 32767) {
                                        MapScreenLimitX = 200;
                                        MapScreenLimitY = 150;
                                    } else {
                                        step = ((distance >> 12) & 7) - 1;
                                        MapScreenLimitX = 400 - step * 32;
                                        MapScreenLimitY = 300 - step * 32;
                                    }
                                    slot->model.header->signature = IsMapCellOnScreen(dx, dy, dz);
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
