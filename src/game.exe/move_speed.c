#include "geometry.h"

void GetMoveSpeed(SVECTOR *vector, short forward, short side, short rotation)
{
    int sine, cosine;

    sine = -rsin(rotation);
    cosine = -rcos(rotation);
    vector->vx = ((short)sine * forward - (short)cosine * side) >> 12;
    vector->vz = ((short)cosine * forward + (short)sine * side) >> 12;
}
