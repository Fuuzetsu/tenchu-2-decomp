#include "trial_editor.h"

void ApplyTrialTerrainVariant(TrialMapCell *cell, TrialTerrainGroup *group)
{
    cell->terrain = group->tiles[cell->terrain_variant];
    cell->heights = TrialTerrainDefinitions[cell->terrain].heights;
    cell->action = TrialTerrainDefinitions[cell->terrain].action;
}
