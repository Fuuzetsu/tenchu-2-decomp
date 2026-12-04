#include "trial_editor.h"

short CanPlaceTrialTerrain(short column, short row, short kind)
{
    TrialMapCell *neighbors[4];
    TrialMapCell *cell = &TrialMapLayout[row][column];
    int i;
    int allowed; /* Action bits tested by the shared object/brush exit. */

    for (i = 0; i < 4; i++)
        neighbors[i] = 0;
    /* Only exact edge values suppress neighbors; coordinates are not bounded. */
    if (column != 0)
        neighbors[1] = &TrialMapLayout[row][column - 1];
    if (column != TRIAL_MAP_COLUMNS - 1)
        neighbors[2] = &TrialMapLayout[row][column + 1];
    if (row != 0)
        neighbors[0] = &TrialMapLayout[row - 1][column];
    if (row != TRIAL_MAP_ROWS - 1)
        neighbors[3] = &TrialMapLayout[row + 1][column];

    if (kind == TRIAL_TERRAIN_GROUP_PIT) {
        if (cell->placement != TRIAL_MAP_NO_PLACEMENT)
            return 0;
        for (i = 0; i < 4; i++) {
            if (neighbors[i]) {
                if (TrialEditorTerrainBrush.action & TRIAL_TERRAIN_PIT) {
                    if (neighbors[i]->action & 0x98)
                        return 0;
                } else if (neighbors[i]->action & 0x460)
                    return 0;
            }
        }
        return 1;
    } else if (kind == TRIAL_TERRAIN_GROUP_DEPRESSION) {
        if (cell->placement != TRIAL_MAP_NO_PLACEMENT &&
            !(TrialEditorTerrainBrush.action & TRIAL_TERRAIN_UNDERGROUND))
            return 0;
        for (i = 0; i < 4; i++) {
            if (neighbors[i]) {
                if (TrialEditorTerrainBrush.action & TRIAL_TERRAIN_UNDERGROUND) {
                    if (neighbors[i]->action & 0x98)
                        return 0;
                } else if (neighbors[i]->action & 0x460)
                    return 0;
            }
        }
        return 1;
    } else if (kind == TRIAL_TERRAIN_GROUP_OVER_WATER || kind == TRIAL_TERRAIN_GROUP_CAVE) {
        if (cell->placement != TRIAL_MAP_NO_PLACEMENT && (short)(TrialEditorTerrainBrush.heights >> 8) >= 6)
            return 0;
        for (i = 0; i < 4; i++) {
            if (neighbors[i]) {
                if (kind == TRIAL_TERRAIN_GROUP_OVER_WATER) {
                    if (neighbors[i]->action & 0x460)
                        return 0;
                } else if (neighbors[i]->action & 0x98)
                    return 0;
            }
        }
        return 1;
    } else if (kind == TRIAL_TERRAIN_GROUP_OBJECT) {
        int index = TrialTerrainGroups[TrialEditorTerrainGroupIndex].tiles[0];
        TrialObjectDefinition *definition = &TrialObjectDefinitions[index];
        int flags = definition->flags & TRIAL_OBJECT_ACTION_MASK;

        if (flags == TRIAL_OBJECT_SINKING_FLOOR || flags == TRIAL_OBJECT_BREAKING_FLOOR)
            allowed = cell->action & TRIAL_TERRAIN_PIT;
        else {
            if (cell->action & TRIAL_TERRAIN_OBJECT_EXCLUSIONS) {
rejected:
                return 0;
            }
            if ((short)(cell->heights >> 8) >= 6)
                return 0;
            if (cell->placement != TRIAL_MAP_NO_PLACEMENT)
                return 0;
            goto accepted;
        }
    } else if (kind == TRIAL_TERRAIN_GROUP_SLOPE) {
        if (cell->placement != TRIAL_MAP_NO_PLACEMENT)
            return 0;
        goto accepted;
    } else {
        if (cell->placement == TRIAL_MAP_NO_PLACEMENT && cell->object == TRIAL_MAP_NO_OBJECT)
            goto accepted;
        if ((short)(TrialEditorTerrainBrush.heights >> 8) >= 6 ||
            (TrialEditorTerrainBrush.action & TRIAL_TERRAIN_TRAP_MASK) == TRIAL_TERRAIN_TRAP_SWITCH)
            return 0;
        allowed = TrialEditorTerrainBrush.action & TRIAL_TERRAIN_PLACEMENT_SURFACES;
    }
    if (!allowed)
        goto rejected;
accepted:
    return 1;
}
