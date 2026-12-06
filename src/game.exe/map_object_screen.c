#include "gte_matrix.h"
#include "gte_projection.h"
#include "map_model.h"

int abs(int value);

/* This one-point probe reuses only the first sixteen scratchpad bytes. The
 * point's pad halfword remains untouched, just as in the larger map probe. */
typedef struct MapObjectScreenScratchpad {
    SVECTOR point;
    short screen[2];
    short limit_x, limit_y;
} MapObjectScreenScratchpad;

#define MAP_OBJECT_SCREEN_SCRATCHPAD ((MapObjectScreenScratchpad *)0x1f800000)

short IsMapObjectOnScreen(short x, short y, short z)
{
    short *screen = MAP_OBJECT_SCREEN_SCRATCHPAD->screen;
    short *limit_x = &MAP_OBJECT_SCREEN_SCRATCHPAD->limit_x;
    short *limit_y = &MAP_OBJECT_SCREEN_SCRATCHPAD->limit_y;
    MATRIX translation;

    *limit_x = 320;
    *limit_y = 256;
    setVector(&MAP_OBJECT_SCREEN_SCRATCHPAD->point, x, y, z);
    translation.t[0] = translation.t[1] = translation.t[2] = 0;
    LoadGteTranslation(&translation);
    LoadGteRotation(&GsWSMATRIX);
    ProjectVertexGte(&MAP_OBJECT_SCREEN_SCRATCHPAD->point);
    StoreGteScreenPoint(screen);
    /* Inclusive signed XY limits; the projected depth is not tested here. */
    if (abs(screen[0]) <= *limit_x && abs(screen[1]) <= *limit_y)
        return 1;
    return 0;
}
