#include "geometry.h"

int ClampInt(int minimum, int maximum, int value)
{
    int result;
    unsigned int difference = value;

    /* Test the lower bound first, retaining wrapped 32-bit subtraction. */
    difference -= minimum;
    result = minimum;
    if ((int)difference > 0) {
        difference = maximum;
        difference -= value;
        result = maximum;
        if ((int)difference > 0)
            result = value;
    }
    return result;
}
