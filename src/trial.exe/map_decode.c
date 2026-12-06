#include "trial_editor.h"

void *memset(void *target, int value, unsigned int bytes);

void DecodeTrialMap(const TrialPackedCell *packed)
{
    int i;
    short object_height;
    TrialMapCell *cell = &TrialMapLayout[0][0];

    TrialLayoutObjectCount = 0;
    memset(cell, 0, sizeof(TrialMapLayout));
    for (i = 0; i < TRIAL_MAP_ROWS * TRIAL_MAP_COLUMNS; i++, packed++, cell++) {
        cell->terrain = packed->terrain & TRIAL_MAP_INDEX_MASK;
        cell->terrain_rotation = packed->terrain >> TRIAL_MAP_ROTATION_SHIFT;
        cell->object = packed->object & TRIAL_MAP_INDEX_MASK;
        cell->object_rotation = packed->object >> TRIAL_MAP_ROTATION_SHIFT;
        cell->heights = TrialTerrainDefinitions[cell->terrain].heights;
        cell->action = TrialTerrainDefinitions[cell->terrain].action;
        FindTrialTerrainVariant(cell->terrain, &cell->terrain_group,
                                &cell->terrain_variant);
        cell->placement = TRIAL_MAP_NO_PLACEMENT;
        cell->unknown9 = 0;
        if (cell->object != TRIAL_MAP_NO_OBJECT)
            TrialLayoutObjectCount++;
    }
    TrialPlacementCount = 0;
    for (i = 0; i < TRIAL_MAP_PLACEMENT_COUNT; i++) {
        if (TrialEditorMissionData.placements[i].kind != TRIAL_MAP_NO_PLACEMENT) {
            cell = &TrialMapLayout[TrialEditorMissionData.placements[i].row]
                                 [TrialEditorMissionData.placements[i].column];
            /* Later placements in the same cell replace the tag, but every
             * occupied placement still contributes to the placement count. */
            cell->placement = i;
            TrialPlacementCount++;
            if (cell->object != TRIAL_MAP_NO_OBJECT) {
                cell->object = TRIAL_MAP_NO_OBJECT;
                TrialLayoutObjectCount--;
            }
            object_height = cell->heights >> 8;
            if (object_height >= 6 ||
                (cell->action & TRIAL_TERRAIN_TRAP_MASK) == TRIAL_TERRAIN_TRAP_SWITCH ||
                !(cell->action & TRIAL_TERRAIN_PLACEMENT_SURFACES)) {
                cell->terrain_group = 0;
                cell->terrain_variant = 0;
                cell->terrain = TrialTerrainGroups[0].tiles[0];
                cell->heights = TrialTerrainDefinitions[cell->terrain].heights;
                cell->action = TrialTerrainDefinitions[cell->terrain].action;
            }
        }
    }
}
