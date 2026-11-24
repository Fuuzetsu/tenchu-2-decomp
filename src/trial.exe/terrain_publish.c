#include "trial_map.h"

void *memset(void *destination, int value, unsigned int size);

void PublishTrialCollisionMap(TerrainNode *nodes, int count)
{
    short x, z, half_width = 32, half_depth = 32;
    int used, column_offset = 32;

    /* TerrainMap has one declared cell; this fixed map contains sixteen. */
    memset(&TrialCollisionMap, 0, sizeof(TerrainMap) + 15 * sizeof(TerrainCell));
    TrialCollisionMap.unknown00 = 0;
    TrialCollisionMap.origin_x = -3200;
    TrialCollisionMap.origin_z = -3200;
    TrialCollisionMap.columns = 4;
    TrialCollisionMap.rows = 4;
    TrialCollisionMap.cell_count = 16;
    CurrentTerrain = &TrialCollisionMap;
    TrialCollisionMap.cell_size = 1600;
    for (z = half_depth; z > -half_depth; z -= 16) {
        for (x = -half_width; x < half_width; x += 16) {
            for (used = 0; used < count && nodes[used].x1 >= x * 100 &&
                 nodes[used].z1 <= z * 100 && nodes[used].x2 <= (x + 16) * 100 &&
                 nodes[used].z2 >= (z - 16) * 100; used++)
                ;
            InitTrialTerrainCell(nodes,
                &CurrentTerrain->cells[((z + half_depth) / 16 - 1) *
                    CurrentTerrain->columns + (x + column_offset) / 16], used);
            nodes += used;
            count -= used;
        }
    }
}
