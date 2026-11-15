#include "gte_projection.h"
#include "map_model.h"

int abs(int value);

#define TestMapPoint(index) \
    if (abs(screen[index * 2]) <= *limit_x && \
        abs(screen[index * 2 + 1]) <= *limit_y) \
        return 1

#define TestMapTriple(index) \
    ProjectThreeVerticesGte(&points[index], &points[index + 1], &points[index + 2]); \
    StoreGteScreenTriple(screen); \
    TestMapPoint(0); \
    TestMapPoint(1); \
    TestMapPoint(2)

short IsMapCellOnScreen(short x, short y, short z)
{
    SVECTOR *points = (SVECTOR *)0x1f800000;
    short *screen = (short *)0x1f800120;
    short *limit_x = (short *)0x1f80012c;
    short *limit_y = (short *)0x1f80012e;
    short *inner_y = (short *)0x1f800130;
    short *outer_y = (short *)0x1f800132;

    *limit_x = MapScreenLimitX;
    *limit_y = MapScreenLimitY;
    if (ResidentMap == 4) {
        *inner_y = 1500;
        *outer_y = 3000;
    } else {
        *inner_y = 4000;
        *outer_y = 8000;
    }
    setVector(&points[0], x, y, z);
    points[1].vx = x - 4000;
    points[1].vz = z - 4000;
    points[2].vx = x + 4000;
    points[2].vz = z - 4000;
    points[3].vx = x - 4000;
    points[3].vz = z + 4000;
    points[4].vx = x + 4000;
    points[4].vz = z + 4000;
    points[5].vx = x - 4000;
    points[5].vz = z - 4000;
    points[6].vx = x + 4000;
    points[6].vz = z - 4000;
    points[7].vx = x - 4000;
    points[7].vz = z + 4000;
    points[8].vx = x + 4000;
    points[1].vy = y - *inner_y;
    points[2].vy = y - *inner_y;
    points[3].vy = y - *inner_y;
    points[4].vy = y - *inner_y;
    points[5].vy = y + *inner_y;
    points[6].vy = y + *inner_y;
    points[7].vy = y + *inner_y;
    points[8].vy = y + *inner_y;
    points[8].vz = z + 4000;

    points[9].vx = x - 8000;
    points[9].vz = z;
    points[10].vx = x;
    points[10].vz = z;
    points[11].vx = x + 8000;
    points[11].vz = z;
    setVector(&points[12], x - 8000, y, z);
    setVector(&points[13], x, y, z);
    setVector(&points[14], x + 8000, y, z);
    points[15].vx = x - 8000;
    points[15].vz = z;
    points[16].vx = x;
    points[16].vz = z;
    points[17].vx = x + 8000;
    points[9].vy = y - *outer_y;
    points[10].vy = y - *outer_y;
    points[11].vy = y - *outer_y;
    points[15].vy = y + *outer_y;
    points[16].vy = y + *outer_y;
    points[17].vy = y + *outer_y;
    points[17].vz = z;

    points[18].vx = x - 8000;
    points[18].vz = z - 8000;
    points[19].vx = x;
    points[19].vz = z - 8000;
    points[20].vx = x + 8000;
    points[20].vz = z - 8000;
    setVector(&points[21], x - 8000, y, z - 8000);
    setVector(&points[22], x, y, z - 8000);
    setVector(&points[23], x + 8000, y, z - 8000);
    points[24].vx = x - 8000;
    points[24].vz = z - 8000;
    points[25].vx = x;
    points[25].vz = z - 8000;
    points[26].vx = x + 8000;
    points[26].vz = z - 8000;
    points[18].vy = y - *outer_y;
    points[19].vy = y - *outer_y;
    points[20].vy = y - *outer_y;
    points[24].vy = y + *outer_y;
    points[25].vy = y + *outer_y;
    points[26].vy = y + *outer_y;

    points[27].vx = x - 8000;
    points[27].vz = z + 8000;
    points[28].vx = x;
    points[28].vz = z + 8000;
    points[29].vx = x + 8000;
    points[29].vz = z + 8000;
    setVector(&points[30], x - 8000, y, z + 8000);
    setVector(&points[31], x, y, z + 8000);
    setVector(&points[32], x + 8000, y, z + 8000);
    points[33].vx = x - 8000;
    points[33].vz = z + 8000;
    points[34].vx = x;
    points[34].vz = z + 8000;
    points[35].vx = x + 8000;
    points[35].vz = z + 8000;
    points[27].vy = y - *outer_y;
    points[28].vy = y - *outer_y;
    points[29].vy = y - *outer_y;
    points[33].vy = y + *outer_y;
    points[34].vy = y + *outer_y;
    points[35].vy = y + *outer_y;

    TestMapTriple(0);
    TestMapTriple(3);
    TestMapTriple(6);
    TestMapTriple(9);
    TestMapTriple(12);
    TestMapTriple(15);
    TestMapTriple(18);
    TestMapTriple(21);
    TestMapTriple(24);
    TestMapTriple(27);
    TestMapTriple(30);
    TestMapTriple(33);
    return 0;
}

#undef TestMapPoint
#undef TestMapTriple
