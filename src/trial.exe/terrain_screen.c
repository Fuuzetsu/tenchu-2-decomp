#include "gte_projection.h"
#include "map_model.h"
#include "trial_map.h"

int abs(int value);

#define TestTerrainPoint(index) \
    if (abs(screen[index * 2]) <= *limit_x && \
        abs(screen[index * 2 + 1]) <= *limit_y) \
        return 1

#define TestTerrainTriple(index) \
    ProjectThreeVerticesGte(&points[index], &points[index + 1], &points[index + 2]); \
    StoreGteScreenTriple(screen); \
    TestTerrainPoint(0); \
    TestTerrainPoint(1); \
    TestTerrainPoint(2)

short IsTrialTerrainOnScreen(short x, short y, short z)
{
    SVECTOR *points = (SVECTOR *)0x1f800000;
    short *screen = (short *)0x1f800120;
    short *limit_x = (short *)0x1f80012c;
    short *limit_y = (short *)0x1f80012e;
    short *inner_y = (short *)0x1f800130;
    short *outer_y = (short *)0x1f800132;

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
    TestTerrainTriple(0);
    TestTerrainTriple(3);
    TestTerrainTriple(6);
    TestTerrainTriple(9);
    TestTerrainTriple(12);
    TestTerrainTriple(15);
    TestTerrainTriple(18);
    TestTerrainTriple(21);
    TestTerrainTriple(24);
    TestTerrainTriple(27);
    TestTerrainTriple(30);
    TestTerrainTriple(33);
    return 0;
}

#undef TestTerrainPoint
#undef TestTerrainTriple
