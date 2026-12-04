#include "geometry.h"

short GetDirection(long dx, long dz, long rotation)
{
    long angle;
    long difference;
    short signed_difference;
    short result;

    angle = ratan2(dx, dz);
    angle += 2048;
    difference = angle - rotation;
    signed_difference = difference;
    result = difference;

    /* Select one wrap after halfword narrowing, rather than reducing modulo. */
    if (signed_difference > 2048)
        result = difference - 4096;
    else if (signed_difference <= -2048)
        result = difference + 4096;
    return result;
}
