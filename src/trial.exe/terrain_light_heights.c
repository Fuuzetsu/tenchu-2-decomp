#include "trial_map.h"

void GetTrialTerrainLightHeights(TrialMapCell *cell, short heights[2])
{
    heights[0] = cell->heights >> 8;
    heights[1] = cell->heights & 255;
    heights[0] += 6;
    heights[1] = 6 - heights[1];
}
