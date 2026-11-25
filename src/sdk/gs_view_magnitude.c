#include "sdk_view.h"

int abs(int value);

long GsMaxViewCoordinate(GsRVIEW2 *view)
{
    long maximum = abs(view->vpx);
    long value;

    /* The pinned abs expansion wraps INT_MIN; comparisons remain signed. */
    value = abs(view->vpy);
    if (maximum < value)
        maximum = value;
    value = abs(view->vpz);
    if (maximum < value)
        maximum = value;
    value = abs(view->vrx);
    if (maximum < value)
        maximum = value;
    value = abs(view->vry);
    if (maximum < value)
        maximum = value;
    value = abs(view->vrz);
    if (maximum < value)
        maximum = value;
    return maximum;
}

int GsViewCoordinateBits(long value)
{
    int bits = 0;

    while (value > 0) {
        value >>= 1;
        bits++;
    }
    return bits;
}
