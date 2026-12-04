#include "terrain.h"
#include "scratchpad.h"

TerrainProbe *ProbeTerrain(int x, int y, int z, short width, TerrainProbe *result)
{
    unsigned short category;
    int height, bit;
    short corner;

    if (result == 0)
    {
        result = &TerrainDefaultProbe;
        result->material = 0;
    }
    if (result->steps.all != 0 || result->height >= 2000)
        TerrainCurrentNode = 0;
    result->floor = GetTerrainHeight(x, y, z, TERRAIN_HEIGHT_UNCACHED);
    /* The old center material remains the transition's source category. */
    if (TerrainBlockedTransitions[(category = (TerrainMaterial >> 12) & 3) |
                                  ((result->material >> 10) & 12)])
        result->floor = TERRAIN_MISSING;
    result->material = TerrainMaterial;
    if (result->floor == TERRAIN_MISSING)
    {
        result->height = 0;
        result->blocked = 15;
        result->steps.side.lower = result->steps.side.higher = 0;
        return result;
    }
    result->height = result->floor - y;
    SetScratchpadStack(0x1f8000fc);
    corner = 0;
    bit = 1;
    result->blocked = result->steps.side.lower = result->steps.side.higher = 0;
    for (; corner < 4; corner++, bit <<= 1)
    {
        height = GetTerrainHeight(x + TerrainCorners[corner][0] * width, y,
                                  z + TerrainCorners[corner][1] * width,
                                  TERRAIN_HEIGHT_UNCACHED);
        if (TerrainAvoidWater && (TerrainMaterial & TERRAIN_CLASS_MASK) == TERRAIN_WATER)
            height = TERRAIN_MISSING;
        if (height == TERRAIN_MISSING ||
            (!(TerrainOptions & TERRAIN_PROBE_WALL_REBOUND) &&
             TerrainBlockedTransitions[((TerrainMaterial >> 12) & 3) + category * 4]))
        {
            result->blocked |= bit;
            continue;
        }
        if (result->height < width * 4 && !(TerrainOptions & TERRAIN_PROBE_WALL_REBOUND) &&
            result->floor - height > 500 &&
            !((result->material | TerrainMaterial) & TERRAIN_SLOPED))
            result->blocked |= bit;
        else if (result->floor < height)
            result->steps.side.lower |= bit;
        else if (height < result->floor)
            result->steps.side.higher |= bit;
    }
    ResetScratchpadStack();
    return result;
}
