#include "map_model.h"

int abs(int value);

void MarkNearbyMapModels(VECTOR *position)
{
    int x, z, nearest_z, remainder_x, remainder_z, i;
    int high_x, high_z, low_x, low_z;
    short y, cell;

    /* Snap around the nearest cell center using truncating signed division. */
    x = position->vx / MAP_CELL_WORLD_SIZE * MAP_CELL_WORLD_SIZE;
    z = position->vz / MAP_CELL_WORLD_SIZE * MAP_CELL_WORLD_SIZE;
    remainder_x = position->vx - x;
    if (abs(remainder_x) > MAP_CELL_WORLD_HALF_SIZE) {
        if (remainder_x > 0)
            x += MAP_CELL_WORLD_SIZE;
        else
            x -= MAP_CELL_WORLD_SIZE;
    }
    remainder_z = position->vz - z;
    if (abs(remainder_z) > MAP_CELL_WORLD_HALF_SIZE) {
        nearest_z = z + MAP_CELL_WORLD_SIZE;
        if (remainder_z <= 0)
            nearest_z = z - MAP_CELL_WORLD_SIZE;
    } else {
        nearest_z = z;
    }
    z = nearest_z;
    if (ResidentMap == GAME_MAP_GOHDA_CASTLE)
        y = (MapOriginY - position->vy / MAP_COORDINATE_SCALE) / MAP_CASTLE_CELL_HEIGHT_UNITS;
    else
        y = (unsigned int)(MapOriginY - position->vy / MAP_COORDINATE_SCALE) >> MAP_CELL_SHIFT;
    if (y >= 0 && y < MapCellsY) {
        high_x = (((x + MAP_CELL_WORLD_HALF_SIZE) / MAP_COORDINATE_SCALE - MapOriginX) >> MAP_CELL_SHIFT) * MapPlaneSize;
        high_z = (((z + MAP_CELL_WORLD_HALF_SIZE) / MAP_COORDINATE_SCALE - MapOriginZ) >> MAP_CELL_SHIFT) * MapCellsY;
        low_z = (((z - MAP_CELL_WORLD_HALF_SIZE) / MAP_COORDINATE_SCALE - MapOriginZ) >> MAP_CELL_SHIFT) * MapCellsY;
        low_x = (((x - MAP_CELL_WORLD_HALF_SIZE) / MAP_COORDINATE_SCALE - MapOriginX) >> MAP_CELL_SHIFT) * MapPlaneSize;
        for (i = 0; i < 4; i++) {
            if (i == 0)
                cell = y + (high_x + high_z);
            else if (i == 1)
                cell = y + (high_x + low_z);
            else if (i == 2)
                cell = y + (low_x + high_z);
            else if (i == 3)
                cell = y + (low_x + low_z);
            /* Only the flattened index is checked; X/Z are not clamped. */
            if (cell >= 0 && cell < MapCellCount) {
                if (!(MapCellSlots[cell] & MAP_CELL_STATUS_MASK) &&
                    MapModelSlots[MapCellSlots[cell]].first_page != MAP_MODEL_NO_PAGE) {
                    MapModelSlots[MapCellSlots[cell]].model.header->signature = 1;
                    if (cell < MapCellCount - 1) {
                        if (!(MapCellSlots[cell + 1] & MAP_CELL_STATUS_MASK) &&
                            MapModelSlots[MapCellSlots[cell + 1]].first_page != MAP_MODEL_NO_PAGE)
                            MapModelSlots[MapCellSlots[cell + 1]].model.header->signature = 1;
                    }
                } else if (cell > 0) {
                    if (!(MapCellSlots[cell - 1] & MAP_CELL_STATUS_MASK) &&
                        MapModelSlots[MapCellSlots[cell - 1]].first_page != MAP_MODEL_NO_PAGE)
                        MapModelSlots[MapCellSlots[cell - 1]].model.header->signature = 1;
                }
            }
        }
    }
}
