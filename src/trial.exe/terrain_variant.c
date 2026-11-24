#include "trial_map.h"

void FindTrialTerrainVariant(short terrain, unsigned char *model,
                             unsigned char *variant)
{
    int i, j;
    TrialTerrainGroup *group;

    /* Retail searches the model count, although loading copies the group count. */
    for (i = 0; i < TrialTerrainModelCount; i++) {
        group = &TrialTerrainGroups[i];
        for (j = 0; j < group->count; j++)
            if (group->tiles[j] == terrain) {
                *model = i;
                *variant = j;
                return;
            }
    }
    *model = 0;
    *variant = 0;
}
