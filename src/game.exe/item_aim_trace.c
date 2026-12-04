#include "item.h"
#include "terrain.h"

int abs(int value);

VECTOR *TraceItemAim(VECTOR *position, SVECTOR *direction, short count)
{
    SVECTOR step;
    int height, x_steps, z_steps, steps;

    if (count <= 0) {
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
    } else
        step = *direction;
    if (step.vx == 0 && step.vz == 0)
        return 0;
    ItemAimTracePosition = *position;
    for (;;) {
        height = GetTerrainHeight(ItemAimTracePosition.vx, ItemAimTracePosition.vy,
                                  ItemAimTracePosition.vz, TERRAIN_HEIGHT_SURFACE);
        if (height == TERRAIN_MISSING)
            break;
        if (TerrainCurrentNode->coverage_mask != TERRAIN_COVERAGE_EMPTY) {
            count--;
            ItemAimTracePosition.vx += step.vx;
            ItemAimTracePosition.vy += step.vy;
            ItemAimTracePosition.vz += step.vz;
        } else {
            x_steps = z_steps = 32767;
            if (step.vx > 0)
                x_steps = (TerrainCurrentNode->x2 * 10 - ItemAimTracePosition.vx) / step.vx;
            else if (step.vx < 0)
                x_steps = (TerrainCurrentNode->x1 * 10 - ItemAimTracePosition.vx) / step.vx;
            if (step.vz > 0)
                z_steps = (TerrainCurrentNode->z2 * 10 - ItemAimTracePosition.vz) / step.vz;
            else if (step.vz < 0)
                z_steps = (TerrainCurrentNode->z1 * 10 - ItemAimTracePosition.vz) / step.vz;
            steps = x_steps;
            if (z_steps < steps)
                steps = z_steps;
            steps++;
            if (steps <= 0)
                steps = 1;
            count -= steps;
            ItemAimTracePosition.vx += step.vx * steps;
            ItemAimTracePosition.vy += step.vy * steps;
            ItemAimTracePosition.vz += step.vz * steps;
            if (abs(ItemAimTracePosition.vy - height) >= 500)
                TerrainCurrentNode = 0;
        }
        if (count <= 0)
            return 0;
    }
    if (TerrainCurrentNode == 0)
        return &ItemAimTracePosition;
    ItemAimTracePosition.vx -= step.vx;
    ItemAimTracePosition.vy -= step.vy;
    ItemAimTracePosition.vz -= step.vz;
    return &ItemAimTracePosition;
}
