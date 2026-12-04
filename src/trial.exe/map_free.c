#include "trial_map.h"
#include "memory.h"

void FreeTrialMap(void)
{
    int i;

    for (i = 0; i < TrialTerrainModelCount; i++) {
        FreeModelInstance(TrialTerrainSourceModels[i]);
        TrialTerrainSourceModels[i] = 0;
    }
    FreePointerBundle(TrialTerrainModelArchive);
    if (MapObjectModelCount) {
        for (i = 0; i < MapObjectModelCount; i++) {
            FreeModelInstance(TrialMapObjectModels[i]);
            TrialMapObjectModels[i] = 0;
        }
        FreePointerBundle(TrialObjectModelArchive);
    }
    if (TrialTerrainWorkspace) {
        vfree(TrialTerrainWorkspace);
        TrialTerrainWorkspace = 0;
    }
    if (TrialCollisionNodes) {
        vfree(TrialCollisionNodes);
        TrialCollisionNodes = 0;
    }
    FreeTrialTerrainModels();
}
