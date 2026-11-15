#include "geometry.h"

int abs(int value);

int GetHorizontalDistance(VECTOR *start, VECTOR *end)
{
    int dx = end->vx - start->vx;
    int dz = end->vz - start->vz;

    if (abs(dx) >= 32767 || abs(dz) >= 32767)
        return 32767;
    return SquareRoot0(dx * dx + dz * dz);
}
