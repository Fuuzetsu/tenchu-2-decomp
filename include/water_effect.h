#ifndef TENCHU2_WATER_EFFECT_H
#define TENCHU2_WATER_EFFECT_H

#include "effect.h"

int rand(void);

static __inline__ void InitWaterSprayParticle(PointEffect *points, int index)
{
    points->points[index].vx = (rand() & 63) + 64;
    if (rand() & 1)
        points->points[index].vx = -points->points[index].vx;
    points->points[index].vy = rand() & 511;
    points->points[index].vz = (rand() & 63) + 64;
    if (rand() & 1)
        points->points[index].vz = -points->points[index].vz;
    points->velocity[index].vy = -80;
    points->velocity[index].vx = points->points[index].vx >> 2;
    points->velocity[index].vz = points->points[index].vz >> 2;
}

#endif
