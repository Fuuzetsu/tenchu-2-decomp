#include "geometry.h"

int abs(int value);

int GetHorizontalDistanceAndDirection(VECTOR *start, VECTOR *end,
                                      short rotation, short *direction)
{
    int dx = end->vx - start->vx;
    int dz = end->vz - start->vz;

    *direction = GetDirection(dx, dz, rotation);
    if (abs(dx) >= 32767 || abs(dz) >= 32767)
        return 32767;
    return SquareRoot0(dx * dx + dz * dz);
}
