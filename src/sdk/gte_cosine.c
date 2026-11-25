#include "sdk_trig.h"

/* Complete GEO_01 object. Unsigned negation retains the INT_MIN wrap. */
int rcos(int angle)
{
    int result;

    if (angle < 0)
        angle = 0u - angle;
    angle &= 4095;
    if (angle <= 2048) {
        if (angle <= 1024)
            result = SdkSineTable[1024 - angle];
        else
            result = -SdkSineTable[angle - 1024];
    } else {
        if (angle > 3072)
            result = SdkSineTable[angle - 3072];
        else
            result = -SdkSineTable[3072 - angle];
    }
    return result;
}
