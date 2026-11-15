#include "geometry.h"

VECTOR *GetVectorDifference(VECTOR *start, VECTOR *end)
{
    VectorDifference.vx = end->vx - start->vx;
    VectorDifference.vy = end->vy - start->vy;
    VectorDifference.vz = end->vz - start->vz;
    return &VectorDifference;
}
