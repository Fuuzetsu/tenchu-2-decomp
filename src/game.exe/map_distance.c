#include "map_model.h"

int abs(int value);

/* Retail has a separate copy of GetVectorLength in the map renderer.
 * Keep signed abs overflow and the wrapped square sum before SDK square root. */
long GetMapVectorLength(long dx, long dy, long dz)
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
