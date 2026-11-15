#include "geometry.h"

void GetMoveVector(VECTOR *vector, short forward, short side, short rotation)
{
    int sine = -rsin(rotation);
    int cosine = -rcos(rotation);

    vector->vx = sine * forward - cosine * side;
    vector->vy = 0;
    vector->vz = cosine * forward + sine * side;
}
