#include "geometry.h"

int VectorCosineS(SVECTOR *first, SVECTOR *second)
{
    int dot;
    int magnitude;

    dot = first->vx * second->vx + first->vy * second->vy +
          first->vz * second->vz;
    magnitude = GetVectorLength(first->vx, first->vy, first->vz) *
                GetVectorLength(second->vx, second->vy, second->vz);
    /* Only positive dot products trigger rescaling; do not take abs(dot). */
    if (dot > 0x7fffe)
    {
        dot /= 4096;
        magnitude /= 4096;
    }
    if (magnitude == 0)
        return 0;
    return (dot << 12) / magnitude;
}
