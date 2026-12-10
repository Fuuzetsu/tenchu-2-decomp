#include "terrain.h"

int abs(int value);

VECTOR *TraverseTerrainRay(VECTOR *position, SVECTOR *direction, short count)
{
    SVECTOR step;
    int mode, submerged, height, x_steps, z_steps, steps;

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
    if (step.vx == 0 && step.vz == 0)
        return 0;
    TerrainTraversalPosition = *position;
    mode = TERRAIN_HEIGHT_SURFACE;
    if (abs(step.vx) < 128 && abs(step.vz) < 128)
        mode = TERRAIN_HEIGHT_UNCACHED;
    if (GetTerrainHeight(TerrainTraversalPosition.vx, TerrainTraversalPosition.vy,
                         TerrainTraversalPosition.vz, TERRAIN_HEIGHT_SURFACE) != TERRAIN_MISSING)
    {
        submerged = (TerrainCurrentNode->material & TERRAIN_CLASS_MASK) == TERRAIN_SUBMERGED;
        do
        {
            height = GetTerrainHeight(TerrainTraversalPosition.vx, TerrainTraversalPosition.vy,
                                      TerrainTraversalPosition.vz, mode);
            if (height == TERRAIN_MISSING)
                goto blocked;
            if (submerged)
            {
                if (!(TerrainCurrentNode->material & TERRAIN_WATER))
                    goto blocked;
            }
            else if ((TerrainCurrentNode->material & TERRAIN_CLASS_MASK) == TERRAIN_SUBMERGED)
                goto blocked;
            if (TerrainCurrentNode->coverage_mask != TERRAIN_COVERAGE_EMPTY)
            {
                count--;
                TerrainTraversalPosition.vx += step.vx;
                TerrainTraversalPosition.vy += step.vy;
                TerrainTraversalPosition.vz += step.vz;
            }
            else
            {
                x_steps = z_steps = 32767;
                if (step.vx > 0)
                    x_steps = (TerrainCurrentNode->x2 * TERRAIN_COORDINATE_SCALE -
                               TerrainTraversalPosition.vx) / step.vx;
                else if (step.vx < 0)
                    x_steps = (TerrainCurrentNode->x1 * TERRAIN_COORDINATE_SCALE -
                               TerrainTraversalPosition.vx) / step.vx;
                if (step.vz > 0)
                    z_steps = (TerrainCurrentNode->z2 * TERRAIN_COORDINATE_SCALE -
                               TerrainTraversalPosition.vz) / step.vz;
                else if (step.vz < 0)
                    z_steps = (TerrainCurrentNode->z1 * TERRAIN_COORDINATE_SCALE -
                               TerrainTraversalPosition.vz) / step.vz;
                steps = x_steps;
                if (z_steps < steps)
                    steps = z_steps;
                steps++;
                if (steps <= 0)
                    steps = 1;
                count -= steps;
                TerrainTraversalPosition.vx += step.vx * steps;
                TerrainTraversalPosition.vy += step.vy * steps;
                TerrainTraversalPosition.vz += step.vz * steps;
                if (abs(TerrainTraversalPosition.vy - height) >= 500)
                    TerrainCurrentNode = 0;
            }
        } while (count > 0);
        return 0;

    blocked:
        /* A missing-cell return may retain an earlier cached node. */
        if (TerrainCurrentNode != 0)
        {
            TerrainTraversalPosition.vx -= step.vx;
            TerrainTraversalPosition.vy -= step.vy;
            TerrainTraversalPosition.vz -= step.vz;
            return &TerrainTraversalPosition;
        }
        return &TerrainTraversalPosition;
    }
    else
        return &TerrainTraversalPosition;
}
