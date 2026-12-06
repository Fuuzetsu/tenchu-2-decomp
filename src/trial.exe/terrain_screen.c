#include "map_visibility.h"
#include "map_model.h"
#include "trial_map.h"

short IsTrialTerrainOnScreen(short x, short y, short z)
{
    SVECTOR *points = MAP_SCREEN_SCRATCHPAD->points;
    short *screen = MAP_SCREEN_SCRATCHPAD->screen;
    short *limit_x = &MAP_SCREEN_SCRATCHPAD->limit_x;
    short *limit_y = &MAP_SCREEN_SCRATCHPAD->limit_y;
    short *inner_y = &MAP_SCREEN_SCRATCHPAD->inner_y;
    short *outer_y = &MAP_SCREEN_SCRATCHPAD->outer_y;

    *limit_x = MapScreenLimitX;
    *limit_y = MapScreenLimitY;
    /* Retain the scratch extent words even though this variant uses constants. */
    *inner_y = 4000;
    *outer_y = 8000;
    /* Center, eight inner corners, then three nine-point outer planes. */
    setVector(&points[0], x, y, z);
    setVector(&points[1], x - 4000, y - 4000, z - 4000);
    setVector(&points[2], x + 4000, y - 4000, z - 4000);
    setVector(&points[3], x - 4000, y - 4000, z + 4000);
    setVector(&points[4], x + 4000, y - 4000, z + 4000);
    setVector(&points[5], x - 4000, y + 4000, z - 4000);
    setVector(&points[6], x + 4000, y + 4000, z - 4000);
    setVector(&points[7], x - 4000, y + 4000, z + 4000);
    setVector(&points[8], x + 4000, y + 4000, z + 4000);
    setVector(&points[9], x - 8000, y - 8000, z);
    setVector(&points[10], x, y - 8000, z);
    setVector(&points[11], x + 8000, y - 8000, z);
    setVector(&points[12], x - 8000, y, z);
    setVector(&points[13], x, y, z);
    setVector(&points[14], x + 8000, y, z);
    setVector(&points[15], x - 8000, y + 8000, z);
    setVector(&points[16], x, y + 8000, z);
    setVector(&points[17], x + 8000, y + 8000, z);
    setVector(&points[18], x - 8000, y - 8000, z - 8000);
    setVector(&points[19], x, y - 8000, z - 8000);
    setVector(&points[20], x + 8000, y - 8000, z - 8000);
    setVector(&points[21], x - 8000, y, z - 8000);
    setVector(&points[22], x, y, z - 8000);
    setVector(&points[23], x + 8000, y, z - 8000);
    setVector(&points[24], x - 8000, y + 8000, z - 8000);
    setVector(&points[25], x, y + 8000, z - 8000);
    setVector(&points[26], x + 8000, y + 8000, z - 8000);
    setVector(&points[27], x - 8000, y - 8000, z + 8000);
    setVector(&points[28], x, y - 8000, z + 8000);
    setVector(&points[29], x + 8000, y - 8000, z + 8000);
    setVector(&points[30], x - 8000, y, z + 8000);
    setVector(&points[31], x, y, z + 8000);
    setVector(&points[32], x + 8000, y, z + 8000);
    setVector(&points[33], x - 8000, y + 8000, z + 8000);
    setVector(&points[34], x, y + 8000, z + 8000);
    setVector(&points[35], x + 8000, y + 8000, z + 8000);

    /* Only projected XY is tested; depth and GTE flags are ignored here. */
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
