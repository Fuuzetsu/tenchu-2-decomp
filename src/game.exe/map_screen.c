#include "map_visibility.h"
#include "map_model.h"

short IsMapCellOnScreen(short x, short y, short z)
{
    SVECTOR *points = MAP_SCREEN_SCRATCHPAD->points;
    short *screen = MAP_SCREEN_SCRATCHPAD->screen;
    short *limit_x = &MAP_SCREEN_SCRATCHPAD->limit_x;
    short *limit_y = &MAP_SCREEN_SCRATCHPAD->limit_y;
    short *inner_y = &MAP_SCREEN_SCRATCHPAD->inner_y;
    short *outer_y = &MAP_SCREEN_SCRATCHPAD->outer_y;

    *limit_x = MapScreenLimitX;
    *limit_y = MapScreenLimitY;
    if (ResidentMap == GAME_MAP_GOHDA_CASTLE) {
        *inner_y = MAP_CASTLE_CELL_WORLD_HEIGHT / 4;
        *outer_y = MAP_CASTLE_CELL_WORLD_HEIGHT / 2;
    } else {
        *inner_y = MAP_CELL_WORLD_SIZE / 4;
        *outer_y = MAP_CELL_WORLD_HALF_SIZE;
    }
    setVector(&points[0], x, y, z);
    points[1].vx = x - MAP_CELL_WORLD_SIZE / 4;
    points[1].vz = z - MAP_CELL_WORLD_SIZE / 4;
    points[2].vx = x + MAP_CELL_WORLD_SIZE / 4;
    points[2].vz = z - MAP_CELL_WORLD_SIZE / 4;
    points[3].vx = x - MAP_CELL_WORLD_SIZE / 4;
    points[3].vz = z + MAP_CELL_WORLD_SIZE / 4;
    points[4].vx = x + MAP_CELL_WORLD_SIZE / 4;
    points[4].vz = z + MAP_CELL_WORLD_SIZE / 4;
    points[5].vx = x - MAP_CELL_WORLD_SIZE / 4;
    points[5].vz = z - MAP_CELL_WORLD_SIZE / 4;
    points[6].vx = x + MAP_CELL_WORLD_SIZE / 4;
    points[6].vz = z - MAP_CELL_WORLD_SIZE / 4;
    points[7].vx = x - MAP_CELL_WORLD_SIZE / 4;
    points[7].vz = z + MAP_CELL_WORLD_SIZE / 4;
    points[8].vx = x + MAP_CELL_WORLD_SIZE / 4;
    points[1].vy = y - *inner_y;
    points[2].vy = y - *inner_y;
    points[3].vy = y - *inner_y;
    points[4].vy = y - *inner_y;
    points[5].vy = y + *inner_y;
    points[6].vy = y + *inner_y;
    points[7].vy = y + *inner_y;
    points[8].vy = y + *inner_y;
    points[8].vz = z + MAP_CELL_WORLD_SIZE / 4;

    points[9].vx = x - MAP_CELL_WORLD_HALF_SIZE;
    points[9].vz = z;
    points[10].vx = x;
    points[10].vz = z;
    points[11].vx = x + MAP_CELL_WORLD_HALF_SIZE;
    points[11].vz = z;
    setVector(&points[12], x - MAP_CELL_WORLD_HALF_SIZE, y, z);
    setVector(&points[13], x, y, z);
    setVector(&points[14], x + MAP_CELL_WORLD_HALF_SIZE, y, z);
    points[15].vx = x - MAP_CELL_WORLD_HALF_SIZE;
    points[15].vz = z;
    points[16].vx = x;
    points[16].vz = z;
    points[17].vx = x + MAP_CELL_WORLD_HALF_SIZE;
    points[9].vy = y - *outer_y;
    points[10].vy = y - *outer_y;
    points[11].vy = y - *outer_y;
    points[15].vy = y + *outer_y;
    points[16].vy = y + *outer_y;
    points[17].vy = y + *outer_y;
    points[17].vz = z;

    points[18].vx = x - MAP_CELL_WORLD_HALF_SIZE;
    points[18].vz = z - MAP_CELL_WORLD_HALF_SIZE;
    points[19].vx = x;
    points[19].vz = z - MAP_CELL_WORLD_HALF_SIZE;
    points[20].vx = x + MAP_CELL_WORLD_HALF_SIZE;
    points[20].vz = z - MAP_CELL_WORLD_HALF_SIZE;
    setVector(&points[21], x - MAP_CELL_WORLD_HALF_SIZE, y, z - MAP_CELL_WORLD_HALF_SIZE);
    setVector(&points[22], x, y, z - MAP_CELL_WORLD_HALF_SIZE);
    setVector(&points[23], x + MAP_CELL_WORLD_HALF_SIZE, y, z - MAP_CELL_WORLD_HALF_SIZE);
    points[24].vx = x - MAP_CELL_WORLD_HALF_SIZE;
    points[24].vz = z - MAP_CELL_WORLD_HALF_SIZE;
    points[25].vx = x;
    points[25].vz = z - MAP_CELL_WORLD_HALF_SIZE;
    points[26].vx = x + MAP_CELL_WORLD_HALF_SIZE;
    points[26].vz = z - MAP_CELL_WORLD_HALF_SIZE;
    points[18].vy = y - *outer_y;
    points[19].vy = y - *outer_y;
    points[20].vy = y - *outer_y;
    points[24].vy = y + *outer_y;
    points[25].vy = y + *outer_y;
    points[26].vy = y + *outer_y;

    points[27].vx = x - MAP_CELL_WORLD_HALF_SIZE;
    points[27].vz = z + MAP_CELL_WORLD_HALF_SIZE;
    points[28].vx = x;
    points[28].vz = z + MAP_CELL_WORLD_HALF_SIZE;
    points[29].vx = x + MAP_CELL_WORLD_HALF_SIZE;
    points[29].vz = z + MAP_CELL_WORLD_HALF_SIZE;
    setVector(&points[30], x - MAP_CELL_WORLD_HALF_SIZE, y, z + MAP_CELL_WORLD_HALF_SIZE);
    setVector(&points[31], x, y, z + MAP_CELL_WORLD_HALF_SIZE);
    setVector(&points[32], x + MAP_CELL_WORLD_HALF_SIZE, y, z + MAP_CELL_WORLD_HALF_SIZE);
    points[33].vx = x - MAP_CELL_WORLD_HALF_SIZE;
    points[33].vz = z + MAP_CELL_WORLD_HALF_SIZE;
    points[34].vx = x;
    points[34].vz = z + MAP_CELL_WORLD_HALF_SIZE;
    points[35].vx = x + MAP_CELL_WORLD_HALF_SIZE;
    points[35].vz = z + MAP_CELL_WORLD_HALF_SIZE;
    points[27].vy = y - *outer_y;
    points[28].vy = y - *outer_y;
    points[29].vy = y - *outer_y;
    points[33].vy = y + *outer_y;
    points[34].vy = y + *outer_y;
    points[35].vy = y + *outer_y;

    ProjectMapScreenTriple(&points[0], screen);
    if (MapScreenPointWithinLimits(&screen[0], limit_x, limit_y))
        return 1;
    if (MapScreenPointWithinLimits(&screen[2], limit_x, limit_y))
        return 1;
    if (MapScreenPointWithinLimits(&screen[4], limit_x, limit_y))
        return 1;
    ProjectMapScreenTriple(&points[3], screen);
    if (MapScreenPointWithinLimits(&screen[0], limit_x, limit_y))
        return 1;
    if (MapScreenPointWithinLimits(&screen[2], limit_x, limit_y))
        return 1;
    if (MapScreenPointWithinLimits(&screen[4], limit_x, limit_y))
        return 1;
    ProjectMapScreenTriple(&points[6], screen);
    if (MapScreenPointWithinLimits(&screen[0], limit_x, limit_y))
        return 1;
    if (MapScreenPointWithinLimits(&screen[2], limit_x, limit_y))
        return 1;
    if (MapScreenPointWithinLimits(&screen[4], limit_x, limit_y))
        return 1;
    ProjectMapScreenTriple(&points[9], screen);
    if (MapScreenPointWithinLimits(&screen[0], limit_x, limit_y))
        return 1;
    if (MapScreenPointWithinLimits(&screen[2], limit_x, limit_y))
        return 1;
    if (MapScreenPointWithinLimits(&screen[4], limit_x, limit_y))
        return 1;
    ProjectMapScreenTriple(&points[12], screen);
    if (MapScreenPointWithinLimits(&screen[0], limit_x, limit_y))
        return 1;
    if (MapScreenPointWithinLimits(&screen[2], limit_x, limit_y))
        return 1;
    if (MapScreenPointWithinLimits(&screen[4], limit_x, limit_y))
        return 1;
    ProjectMapScreenTriple(&points[15], screen);
    if (MapScreenPointWithinLimits(&screen[0], limit_x, limit_y))
        return 1;
    if (MapScreenPointWithinLimits(&screen[2], limit_x, limit_y))
        return 1;
    if (MapScreenPointWithinLimits(&screen[4], limit_x, limit_y))
        return 1;
    ProjectMapScreenTriple(&points[18], screen);
    if (MapScreenPointWithinLimits(&screen[0], limit_x, limit_y))
        return 1;
    if (MapScreenPointWithinLimits(&screen[2], limit_x, limit_y))
        return 1;
    if (MapScreenPointWithinLimits(&screen[4], limit_x, limit_y))
        return 1;
    ProjectMapScreenTriple(&points[21], screen);
    if (MapScreenPointWithinLimits(&screen[0], limit_x, limit_y))
        return 1;
    if (MapScreenPointWithinLimits(&screen[2], limit_x, limit_y))
        return 1;
    if (MapScreenPointWithinLimits(&screen[4], limit_x, limit_y))
        return 1;
    ProjectMapScreenTriple(&points[24], screen);
    if (MapScreenPointWithinLimits(&screen[0], limit_x, limit_y))
        return 1;
    if (MapScreenPointWithinLimits(&screen[2], limit_x, limit_y))
        return 1;
    if (MapScreenPointWithinLimits(&screen[4], limit_x, limit_y))
        return 1;
    ProjectMapScreenTriple(&points[27], screen);
    if (MapScreenPointWithinLimits(&screen[0], limit_x, limit_y))
        return 1;
    if (MapScreenPointWithinLimits(&screen[2], limit_x, limit_y))
        return 1;
    if (MapScreenPointWithinLimits(&screen[4], limit_x, limit_y))
        return 1;
    ProjectMapScreenTriple(&points[30], screen);
    if (MapScreenPointWithinLimits(&screen[0], limit_x, limit_y))
        return 1;
    if (MapScreenPointWithinLimits(&screen[2], limit_x, limit_y))
        return 1;
    if (MapScreenPointWithinLimits(&screen[4], limit_x, limit_y))
        return 1;
    ProjectMapScreenTriple(&points[33], screen);
    if (MapScreenPointWithinLimits(&screen[0], limit_x, limit_y))
        return 1;
    if (MapScreenPointWithinLimits(&screen[2], limit_x, limit_y))
        return 1;
    if (MapScreenPointWithinLimits(&screen[4], limit_x, limit_y))
        return 1;
    return 0;
}
