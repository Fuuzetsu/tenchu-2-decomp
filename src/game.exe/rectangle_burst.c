#include "particle_burst.h"

void InitRectangleBurst(PointEffect *points, VECTOR *position, SVECTOR *controls, int gravity)
{
    InitParticleBurst(points, position, controls, gravity, RectangleBurstWeights, RectangleBurstShifts);
}
