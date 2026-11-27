#include "trial_editor.h"

/* Complete predicate draft: 1,112 versus 1,120 retail bytes. */
short CanPlaceTrialTerrain(short column, short row, short kind)
{
    TrialMapCell *neighbors[4];
    TrialMapCell *cell = &TrialMapLayout[row][column];
    int i;

    for (i = 3; i >= 0; i--)
        neighbors[i] = 0;
    /* Only exact edge values suppress neighbors; coordinates are not bounded. */
    if (column != 0)
        neighbors[1] = &TrialMapLayout[row][column - 1];
    if (column != 31)
        neighbors[2] = &TrialMapLayout[row][column + 1];
    if (row != 0)
        neighbors[0] = &TrialMapLayout[row - 1][column];
    if (row != 31)
        neighbors[3] = &TrialMapLayout[row + 1][column];

    if (kind == 32) {
        if (cell->placement != 255)
            return 0;
        for (i = 0; i < 4; i++) {
            if (neighbors[i]) {
                if (TrialEditorTerrainBrush.action & 0x40) {
                    if (neighbors[i]->action & 0x98)
                        return 0;
                } else if (neighbors[i]->action & 0x460)
                    return 0;
            }
        }
        return 1;
    } else if (kind == 1) {
        if (cell->placement != 255 && !(TrialEditorTerrainBrush.action & 0x400))
            return 0;
        for (i = 0; i < 4; i++) {
            if (neighbors[i]) {
                if (TrialEditorTerrainBrush.action & 0x400) {
                    if (neighbors[i]->action & 0x98)
                        return 0;
                } else if (neighbors[i]->action & 0x460)
                    return 0;
            }
        }
        return 1;
    } else if (kind == 4 || kind == 8) {
        if (cell->placement != 255 && (TrialEditorTerrainBrush.heights >> 8) >= 6)
            return 0;
        for (i = 0; i < 4; i++) {
            if (neighbors[i]) {
                if (kind == 4) {
                    if (neighbors[i]->action & 0x460)
                        return 0;
                } else if (neighbors[i]->action & 0x98)
                    return 0;
            }
        }
        return 1;
    } else if (kind == 64) {
        int flags = TrialObjectDefinitions[
            TrialTerrainGroups[TrialEditorTerrainGroupIndex].tiles[0]].flags & 0xf000;

        if (flags == 0x1000 || flags == 0x2000)
            return (cell->action & 0x40) != 0;
        if (cell->action & 0x4ce)
            return 0;
        if ((cell->heights >> 8) >= 6)
            return 0;
        return cell->placement == 255;
    } else if (kind == 16)
        return cell->placement == 255;
    else {
        if (cell->placement == 255 && cell->object == 63)
            return 1;
        if ((TrialEditorTerrainBrush.heights >> 8) >= 6 ||
            (TrialEditorTerrainBrush.action & TRIAL_TERRAIN_TRAP_MASK) == TRIAL_TERRAIN_TRAP_SWITCH)
            return 0;
        return (TrialEditorTerrainBrush.action & 0x431) != 0;
    }
}
