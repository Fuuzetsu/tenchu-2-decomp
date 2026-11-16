#include "geometry.h"

int ClampInt(int minimum, int maximum, int value)
{
    int from_minimum = (int)((unsigned int)value - (unsigned int)minimum);
    int to_maximum = (int)((unsigned int)maximum - (unsigned int)value);

    return from_minimum <= 0 ? minimum : to_maximum <= 0 ? maximum : value;
}
