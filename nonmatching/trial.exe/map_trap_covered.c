#include "trial_map.h"

int IsTrialTrapCovered(TerrainNode *nodes, int count, int row, int column)
{
    int i = 0;
    TrialMapCell *cell = TrialMapLayout + column + row * 32;
    int x = TrialTrapProbeOffsets[cell->terrain_rotation][0] + 100 - (16 - column) * 200;
    int z = (16 - row) * 200 + (TrialTrapProbeOffsets[cell->terrain_rotation][1] - 100);
    int y = -((cell->heights >> 8) * 100) + 50;

    for (; i < count; i++) {
        if (nodes[i].x1 < x && x < nodes[i].x2 &&
            nodes[i].z1 < z && z < nodes[i].z2 && nodes[i].y < y)
            return 1;
    }
    return 0;
}
