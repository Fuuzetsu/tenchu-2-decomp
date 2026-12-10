#include "trial_map.h"

void *memset(void *destination, int value, unsigned int size);

void PublishTrialCollisionMap(TerrainNode *nodes, int count)
{
    /* Traversal uses half-tile steps, converted to stored terrain units below. */
    short x, z, half_width = TRIAL_MAP_COLUMNS, half_depth = TRIAL_MAP_ROWS;
    int used, column_offset = TRIAL_MAP_COLUMNS;

    memset(&TrialCollisionMap, 0, sizeof(TrialCollisionMap));
    TrialCollisionMap.terrain.unknown00 = 0;
    TrialCollisionMap.terrain.origin_x = -TRIAL_COLLISION_HALF_WIDTH;
    TrialCollisionMap.terrain.origin_z = -TRIAL_COLLISION_HALF_DEPTH;
    TrialCollisionMap.terrain.columns = TRIAL_COLLISION_COLUMNS;
    TrialCollisionMap.terrain.rows = TRIAL_COLLISION_ROWS;
    TrialCollisionMap.terrain.cell_count = TRIAL_COLLISION_CELLS;
    CurrentTerrain = &TrialCollisionMap.terrain;
    TrialCollisionMap.terrain.cell_size = TRIAL_COLLISION_CELL_SIZE;
    for (z = half_depth; z > -half_depth; z -= TRIAL_COLLISION_CHUNK_HALF_TILES) {
        for (x = -half_width; x < half_width; x += TRIAL_COLLISION_CHUNK_HALF_TILES) {
            for (used = 0; used < count &&
                 nodes[used].x1 >= x * TRIAL_COLLISION_HALF_TILE_SIZE &&
                 nodes[used].z1 <= z * TRIAL_COLLISION_HALF_TILE_SIZE &&
                 nodes[used].x2 <= (x + TRIAL_COLLISION_CHUNK_HALF_TILES) *
                     TRIAL_COLLISION_HALF_TILE_SIZE &&
                 nodes[used].z2 >= (z - TRIAL_COLLISION_CHUNK_HALF_TILES) *
                     TRIAL_COLLISION_HALF_TILE_SIZE;
                 used++)
                ;
            InitTrialTerrainCell(nodes,
                &CurrentTerrain->cells[((z + half_depth) / TRIAL_COLLISION_CHUNK_HALF_TILES - 1) *
                    CurrentTerrain->columns +
                    (x + column_offset) / TRIAL_COLLISION_CHUNK_HALF_TILES], used);
            nodes += used;
            count -= used;
        }
    }
}
