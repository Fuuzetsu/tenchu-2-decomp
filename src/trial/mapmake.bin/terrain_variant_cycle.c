#include "trial_editor.h"

int CycleTrialTerrainVariant(TrialMapCell *cell, short reverse)
{
    TrialTerrainGroup *group = &TrialTerrainGroups[cell->terrain_group];
    unsigned char variant;

    if (!reverse) {
        if (group->kind != TRIAL_TERRAIN_GROUP_DEPRESSION) {
            variant = cell->terrain_variant + 1 < group->count ?
                cell->terrain_variant + 1 : 0;
            if ((short)(TrialTerrainDefinitions[group->tiles[variant]].heights >> 8) >= 6)
                if (cell->placement != TRIAL_MAP_NO_PLACEMENT || cell->object != TRIAL_MAP_NO_OBJECT)
                    return 1;
            cell->terrain_variant = variant;
        } else
            cell->terrain_variant = cell->terrain_variant ?
                cell->terrain_variant - 1 : group->count - 1;
    } else {
        if (group->kind != TRIAL_TERRAIN_GROUP_DEPRESSION) {
            variant = cell->terrain_variant ? cell->terrain_variant - 1 :
                group->count - 1;
            if ((short)(TrialTerrainDefinitions[group->tiles[variant]].heights >> 8) >= 6)
                if (cell->placement != TRIAL_MAP_NO_PLACEMENT || cell->object != TRIAL_MAP_NO_OBJECT)
                    return 1;
            cell->terrain_variant = variant;
        } else
            cell->terrain_variant = cell->terrain_variant + 1 < group->count ?
                cell->terrain_variant + 1 : 0;
    }
    ApplyTrialTerrainVariant(cell, group);
    return 0;
}
