#ifndef TENCHU2_PARTICLE_BURST_H
#define TENCHU2_PARTICLE_BURST_H

#include "effect.h"

extern int PointBurstWeights[12][4], PointBurstShifts[12];
extern int RectangleBurstWeights[12][4], RectangleBurstShifts[12];

static __inline__ void InitParticleBurst(PointEffect *points, VECTOR *position,
                                        SVECTOR *controls, int gravity,
                                        int weights[12][4], int shifts[12])
{
    int i;

    points->position = *position;
    for (i = 0; i < 12; i++)
    {
        points->velocity[i].vx = (controls[0].vx * weights[i][0] +
                                  controls[1].vx * weights[i][1] +
                                  controls[2].vx * weights[i][2] +
                                  controls[3].vx * weights[i][3]) >> 4;
        points->velocity[i].vy = (controls[0].vy * weights[i][0] +
                                  controls[1].vy * weights[i][1] +
                                  controls[2].vy * weights[i][2] +
                                  controls[3].vy * weights[i][3]) >> 4;
        points->velocity[i].vz = (controls[0].vz * weights[i][0] +
                                  controls[1].vz * weights[i][1] +
                                  controls[2].vz * weights[i][2] +
                                  controls[3].vz * weights[i][3]) >> 4;
        points->points[i].vx = points->velocity[i].vx << shifts[i];
        points->points[i].vy = points->velocity[i].vy << shifts[i];
        points->points[i].vz = points->velocity[i].vz << shifts[i];
    }
    points->gravity = gravity;
}

#endif
