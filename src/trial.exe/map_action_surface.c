#include "trial_map.h"

void TagTrialActionSurface(TerrainNode *nodes, int count, int row, int column,
                           int height, int action)
{
    int i = 0;
    int x = -((16 - column) * 200) + 100;
    int z = (16 - row) * 200 - 100;

    for (; i < count; i++) {
        if (nodes[i].x1 < x && x < nodes[i].x2 &&
            nodes[i].z1 < z && z < nodes[i].z2 && nodes[i].y == height) {
            nodes[i].material = (nodes[i].material & 0xf000) | TERRAIN_EFFECT | (action & 127);
            return;
        }
    }
}
