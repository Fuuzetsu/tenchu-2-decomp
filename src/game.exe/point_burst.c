#include "particle_burst.h"

void InitPointBurst(PointEffect *points, VECTOR *position, SVECTOR *controls, int gravity)
{
    InitParticleBurst(points, position, controls, gravity, PointBurstWeights, PointBurstShifts);
}

void InitDirectedPointBurst(PointEffect *points, VECTOR *position, SVECTOR *direction, short spread)
{
    SVECTOR controls[4];

    controls[0].vx = controls[2].vx = direction->vx + ((spread * direction->vz) >> 4);
    controls[1].vx = controls[3].vx = direction->vx - ((spread * direction->vz) >> 4);
    controls[0].vz = controls[2].vz = direction->vz - ((spread * direction->vx) >> 4);
    controls[1].vz = controls[3].vz = direction->vz + ((spread * direction->vx) >> 4);
    controls[0].vy = controls[1].vy = spread;
    controls[2].vy = controls[3].vy = -spread;
    InitPointBurst(points, position, controls, 0);
}
