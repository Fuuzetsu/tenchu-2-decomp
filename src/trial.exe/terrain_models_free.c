#include "trial_map.h"
#include "memory.h"

void FreeTrialTerrainModels(void)
{
    int i;

    for (i = 0; i < TrialTerrainChunkCount; i++) {
        vfree(TrialTerrainChunks[i]->header);
        FreeModelInstance(TrialTerrainChunks[i]);
        TrialTerrainChunks[i] = 0;
    }
    TrialTerrainChunkCount = 0;
}
