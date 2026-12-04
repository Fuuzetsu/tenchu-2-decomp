#include "trial_map.h"

void *memset(void *destination, int value, unsigned int size);

void PublishTrialCollisionMap(TerrainNode *nodes, int count)
{
    short x, z, half_width = 32, half_depth = 32;
    int used, column_offset = 32;

    memset(&TrialCollisionMap, 0, sizeof(TrialCollisionMap));
    TrialCollisionMap.terrain.unknown00 = 0;
    TrialCollisionMap.terrain.origin_x = -3200;
    TrialCollisionMap.terrain.origin_z = -3200;
    TrialCollisionMap.terrain.columns = TRIAL_COLLISION_COLUMNS;
    TrialCollisionMap.terrain.rows = TRIAL_COLLISION_ROWS;
    TrialCollisionMap.terrain.cell_count = TRIAL_COLLISION_CELLS;
    CurrentTerrain = &TrialCollisionMap.terrain;
    TrialCollisionMap.terrain.cell_size = 1600;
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
