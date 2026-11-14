#include "geometry.h"

/* T1 EFFECT.C, verified against JP GAME.EXE 8005ee14. */
void GetVectorRotation(VECTOR *start, VECTOR *end, int *rx, int *ry)
{
    int dx;
    int dy;
    int dz;

    dx = end->vx - start->vx;
    dz = end->vz - start->vz;
    dy = end->vy - start->vy;
    *ry = ratan2(-dx, -dz);
    *rx = ratan2(dy, SquareRoot0(dx * dx + dz * dz));
}
