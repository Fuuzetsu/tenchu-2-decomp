#ifndef TENCHU2_MAP_VISIBILITY_H
#define TENCHU2_MAP_VISIBILITY_H

#include "gte_projection.h"

/* The 36 input points occupy 0x120 bytes. The projected XY triple and four
 * limit/extent halfwords follow, ending at scratchpad offset 0x134. Point pad
 * fields are never initialized; TRIAL writes the extents but does not read them. */
typedef struct MapScreenScratchpad {
    SVECTOR points[36];
    short screen[6];
    short limit_x, limit_y;
    short inner_y, outer_y;
} MapScreenScratchpad;

#define MAP_SCREEN_SCRATCHPAD ((MapScreenScratchpad *)0x1f800000)

/* These game visibility probes use projected XY only; GTE depth and flags
 * are not rejection criteria. Each caller decides when to return. */
int abs(int value);

static inline void ProjectMapScreenTriple(SVECTOR *points, short *screen)
{
    ProjectThreeVerticesGte(&points[0], &points[1], &points[2]);
    StoreGteScreenTriple(screen);
}

#define MapScreenPointWithinLimits(point, limit_x, limit_y) \
    (abs((point)[0]) <= *(limit_x) && abs((point)[1]) <= *(limit_y))

#endif
