#include "trial_map.h"
#include "memory.h"

void FreeTrialTerrainModels(void)
{
    int i;

    for (i = 0; i < TrialTerrainChunkCount; i++) {
        vfree(TrialTerrainModels[i]->header);
        FreeModelInstance(TrialTerrainModels[i]);
        TrialTerrainModels[i] = 0;
    }
    TrialTerrainChunkCount = 0;
}
