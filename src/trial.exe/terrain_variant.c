#include "trial_map.h"

void FindTrialTerrainVariant(short terrain, unsigned char *group_index,
                             unsigned char *variant)
{
    int i, j;
    TrialTerrainGroup *group;

    /* Retail uses the model count, not the copied group count. A miss can
     * continue into neighboring state; do not bound this by GroupCount. */
    for (i = 0; i < TrialTerrainModelCount; i++) {
        group = &TrialTerrainGroups[i];
        for (j = 0; j < group->count; j++)
            if (group->tiles[j] == terrain) {
                *group_index = i;
                *variant = j;
                return;
            }
    }
    *group_index = 0;
    *variant = 0;
}
