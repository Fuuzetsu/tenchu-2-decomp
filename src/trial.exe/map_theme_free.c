#include "trial_map.h"
#include "memory.h"

/* The editor's theme-only teardown leaves generated chunks and build scratch. */
void FreeTrialMapTheme(void)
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
    vfree(TrialTerrainWorkspace);
    TrialTerrainWorkspace = 0;
}
