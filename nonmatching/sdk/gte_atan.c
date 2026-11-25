#include "sdk_trig.h"

/* Preserve the full-word signs before magnitude reduction. INT_MIN wraps;
 * it is not rejected or clamped. The two zero/INT_MIN pairs still divide by zero. */
long ratan2(long y, long x)
{
    int negative_x = 0;
    int negative_y = 0;
    long angle;

    if (x < 0) {
        negative_x = 1;
        x = 0u - x;
    }
    if (y < 0) {
        negative_y = 1;
        y = 0u - y;
    }
    if (x == 0 && y == 0)
        return 0;
    /* The numerator chooses the scaling path before the signed division. */
    if (y < x) {
        if (y & 0x7fe00000)
            y /= x >> 10;
        else
            y = (long)((unsigned long)y << 10) / x;
        angle = SdkAtanTable[y];
    } else {
        if (x & 0x7fe00000)
            y = x / (y >> 10);
        else
            y = (long)((unsigned long)x << 10) / y;
        angle = 1024 - SdkAtanTable[y];
    }
    if (negative_x)
        angle = 2048 - angle;
    if (negative_y)
        angle = 0u - angle;
    return angle;
}
