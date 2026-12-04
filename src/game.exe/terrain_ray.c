#include "terrain.h"

int abs(int value);

VECTOR *TraceTerrainRay(VECTOR *position, SVECTOR *direction, short count)
{
    SVECTOR step;
    int mode, submerged;

    if (count <= 0)
    {
        if (SquareRoot0(VectorNormalSS(direction, &step)) == 0)
            return 0;
        step.vx >>= 4;
        step.vy >>= 4;
        step.vz >>= 4;
        if (count == 0)
            count = (unsigned long)SquareRoot0(direction->vx * direction->vx +
                     direction->vy * direction->vy + direction->vz * direction->vz) >> 8;
        else
            count = 62;
    }
    else
        step = *direction;
    TerrainRayPosition = *position;
    mode = TERRAIN_HEIGHT_SURFACE;
    if (abs(step.vx) < 128 && abs(step.vz) < 128)
        mode = TERRAIN_HEIGHT_UNCACHED;
    if (GetTerrainHeight(TerrainRayPosition.vx, TerrainRayPosition.vy,
                         TerrainRayPosition.vz, TERRAIN_HEIGHT_SURFACE) == TERRAIN_MISSING)
        return &TerrainRayPosition;
    submerged = (TerrainCurrentNode->material & TERRAIN_CLASS_MASK) == TERRAIN_SUBMERGED;
    /* The preflight sample is repeated; postdecrement permits count+1 steps. */
    do
    {
        if (GetTerrainHeight(TerrainRayPosition.vx, TerrainRayPosition.vy,
                             TerrainRayPosition.vz, mode) == TERRAIN_MISSING)
            goto blocked;
        if (submerged)
        {
            if (!(TerrainCurrentNode->material & TERRAIN_WATER))
                goto blocked;
        }
        else if ((TerrainCurrentNode->material & TERRAIN_CLASS_MASK) == TERRAIN_SUBMERGED)
            goto blocked;
        TerrainRayPosition.vx += step.vx;
        TerrainRayPosition.vy += step.vy;
        TerrainRayPosition.vz += step.vz;
    } while (count-- > 0);
    return 0;

blocked:
    TerrainRayPosition.vx -= step.vx;
    TerrainRayPosition.vy -= step.vy;
    TerrainRayPosition.vz -= step.vz;
    return &TerrainRayPosition;
}
