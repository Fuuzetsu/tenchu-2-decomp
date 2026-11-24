#include "trial_map.h"

void *memset(void *target, int value, unsigned int bytes);

void DecodeTrialMap(const TrialPackedCell *packed)
{
    int i;
    TrialMapCell *cell;

    TrialLayoutObjectCount = 0;
    memset(TrialMapLayout, 0, sizeof(TrialMapLayout));
    for (i = 0, cell = &TrialMapLayout[0][0]; i < 32 * 32; i++, cell++) {
        cell->terrain = packed[i].terrain & 63;
        cell->terrain_rotation = packed[i].terrain >> 6;
        cell->object = packed[i].object & 63;
        cell->object_rotation = packed[i].object >> 6;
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
        if (TrialMapPlacements[i].kind != 255) {
            cell = &TrialMapLayout[TrialMapPlacements[i].row]
                                 [TrialMapPlacements[i].column];
            cell->placement = i;
            TrialPlacementCount++;
            if (cell->object != 63) {
                cell->object = 63;
                TrialLayoutObjectCount--;
            }
            if ((cell->heights >> 8) >= 6 ||
                (cell->action & 0xf000) == 0x5000 || !(cell->action & 0x431)) {
                cell->terrain_model = 0;
                cell->terrain_variant = 0;
                cell->terrain = TrialTerrainGroups[0].tiles[0];
                cell->heights = TrialTerrainDefinitions[cell->terrain].heights;
                cell->action = TrialTerrainDefinitions[cell->terrain].action;
            }
        }
    }
}
