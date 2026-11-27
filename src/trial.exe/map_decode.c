#include "trial_editor.h"

void *memset(void *target, int value, unsigned int bytes);

void DecodeTrialMap(const TrialPackedCell *packed)
{
    int i;
    short object_height;
    TrialMapCell *cell = &TrialMapLayout[0][0];

    TrialLayoutObjectCount = 0;
    memset(cell, 0, sizeof(TrialMapLayout));
    for (i = 0; i < 32 * 32; i++, packed++, cell++) {
        cell->terrain = packed->terrain & 63;
        cell->terrain_rotation = packed->terrain >> 6;
        cell->object = packed->object & 63;
        cell->object_rotation = packed->object >> 6;
        cell->heights = TrialTerrainDefinitions[cell->terrain].heights;
        cell->action = TrialTerrainDefinitions[cell->terrain].action;
        FindTrialTerrainVariant(cell->terrain, &cell->terrain_model,
                                &cell->terrain_variant);
        cell->placement = 255;
        cell->unknown9 = 0;
        if (cell->object != 63)
            TrialLayoutObjectCount++;
    }
    TrialPlacementCount = 0;
    for (i = 0; i < 20; i++) {
        if (TrialEditorMissionData.placements[i].kind != 255) {
            cell = &TrialMapLayout[TrialEditorMissionData.placements[i].row]
                                 [TrialEditorMissionData.placements[i].column];
            /* Later placements in the same cell replace the tag, but every
             * occupied placement still contributes to the placement count. */
            cell->placement = i;
            TrialPlacementCount++;
            if (cell->object != 63) {
                cell->object = 63;
                TrialLayoutObjectCount--;
            }
            object_height = cell->heights >> 8;
            if (object_height >= 6 ||
                (cell->action & TRIAL_TERRAIN_TRAP_MASK) == TRIAL_TERRAIN_TRAP_SWITCH ||
                !(cell->action & 0x431)) {
                cell->terrain_model = 0;
                cell->terrain_variant = 0;
                cell->terrain = TrialTerrainGroups[0].tiles[0];
                cell->heights = TrialTerrainDefinitions[cell->terrain].heights;
                cell->action = TrialTerrainDefinitions[cell->terrain].action;
            }
        }
    }
}
