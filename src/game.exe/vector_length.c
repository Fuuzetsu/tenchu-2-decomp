#include "geometry.h"

int abs(int value);

/* T2 raises T1's rescale threshold and uses arithmetic shifts, not division. */
long GetVectorLength(long dx, long dy, long dz)
{
    if (abs(dx) > 32767 || abs(dy) > 32767 || abs(dz) > 32767)
    {
        dx >>= 8;
        dy >>= 8;
        dz >>= 8;
        return SquareRoot0(dx * dx + dy * dy + dz * dz) << 8;
    }
    return SquareRoot0(dx * dx + dy * dy + dz * dz);
}
