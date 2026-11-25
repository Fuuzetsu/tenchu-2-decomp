#include "sdk_trig.h"

/* Complete GEO_00 object; the public entry preserves sign before reduction. */
int rsin(int angle)
{
    int result;

    if (angle >= 0)
        result = sin_1(angle & 4095);
    else
        result = -sin_1((0u - angle) & 4095);
    return result;
}

int sin_1(int angle)
{
    int result;

    if (angle <= 2048) {
        if (angle <= 1024)
            result = SdkSineTable[angle];
        else
            result = SdkSineTable[2048 - angle];
    } else {
        if (angle > 3072)
            result = -SdkSineTable[4096 - angle];
        else
            result = -SdkSineTable[angle - 2048];
    }
    return result;
}
