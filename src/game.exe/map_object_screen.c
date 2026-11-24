#include "gte_matrix.h"
#include "gte_projection.h"
#include "map_model.h"

int abs(int value);

short IsMapObjectOnScreen(short x, short y, short z)
{
    short *screen = (short *)0x1f800008;
    short *limit_x = (short *)0x1f80000c;
    short *limit_y = (short *)0x1f80000e;
    MATRIX translation;

    *limit_x = 320;
    *limit_y = 256;
    setVector((SVECTOR *)0x1f800000, x, y, z);
    translation.t[0] = translation.t[1] = translation.t[2] = 0;
    LoadGteTranslation(&translation);
    LoadGteRotation(&MapViewRotation);
    ProjectVertexGte((SVECTOR *)0x1f800000);
    StoreGteScreenPoint(screen);
    /* Inclusive signed XY limits; the projected depth is not tested here. */
    if (abs(screen[0]) <= *limit_x && abs(screen[1]) <= *limit_y)
        return 1;
    return 0;
}
