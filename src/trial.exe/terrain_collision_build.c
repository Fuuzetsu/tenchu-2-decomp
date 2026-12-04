#include "trial_map.h"
#include "memory.h"

void *memset(void *destination, int value, unsigned int size);

void BuildTrialCollisionMap(void)
{
    short row, column, columns = TRIAL_COLLISION_COLUMNS, rows = TRIAL_COLLISION_ROWS;
    int count;
    TerrainNode *node;

    count = CountTrialTerrainNodes();
    TrialTerrainBuildScratch = valloc(count * sizeof(TerrainNode));
    memset(TrialTerrainBuildScratch, 0, count * sizeof(TerrainNode));
    node = TrialTerrainBuildScratch;
    for (row = 0; row < rows; row++) {
        for (column = 0; column < columns; column++)
            node += BuildTrialTerrainNodes(node, column, row);
    }
    /* Retail passes the allocated count, including any zero-filled spare nodes. */
    InitTrialMapObjects(TrialTerrainBuildScratch, count);
    PublishTrialCollisionMap(TrialTerrainBuildScratch, count);
}
