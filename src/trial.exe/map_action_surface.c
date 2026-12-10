#include "trial_map.h"

void TagTrialActionSurface(TerrainNode *nodes, int count, int row, int column,
                           int height, int action)
{
    int i = 0;
    int x = -((TRIAL_MAP_COLUMNS / 2 - column) * TRIAL_COLLISION_TILE_SIZE) +
        TRIAL_COLLISION_HALF_TILE_SIZE;
    int z = (TRIAL_MAP_ROWS / 2 - row) * TRIAL_COLLISION_TILE_SIZE -
        TRIAL_COLLISION_HALF_TILE_SIZE;

    for (; i < count; i++) {
        if (nodes[i].x1 < x && x < nodes[i].x2 &&
            nodes[i].z1 < z && z < nodes[i].z2 && nodes[i].y == height) {
            /* Keep shape/transition bits, replace the class and low-byte data.
             * Trial surface tags retain only seven bits of the action index. */
            nodes[i].material = (nodes[i].material & 0xf000) | TERRAIN_EFFECT | (action & 127);
            return;
        }
    }
}
