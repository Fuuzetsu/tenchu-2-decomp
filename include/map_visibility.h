#ifndef TENCHU2_MAP_VISIBILITY_H
#define TENCHU2_MAP_VISIBILITY_H

#include "gte_projection.h"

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
