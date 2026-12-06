#include "trial_map.h"

int CountTrialTerrainNodes(void)
{
    TrialMapCell *cell = &TrialMapLayout[0][0];
    int row, column, count = 0;
    short flags;

    for (row = 0; row < TRIAL_MAP_ROWS; row++) {
        for (column = 0; column < TRIAL_MAP_COLUMNS; column++) {
            if (cell->action & (TRIAL_TERRAIN_OVER_WATER | TRIAL_TERRAIN_CAVE))
                count += 3;
            else if (cell->action & (TRIAL_TERRAIN_WATER | TRIAL_TERRAIN_WHIRLPOOL))
                count += 2;
            else
                count++;
            if (cell->object != TRIAL_MAP_NO_OBJECT) {
                flags = TrialObjectDefinitions[cell->object].flags;
                /* Retail compares the entire flags word with FULL here,
                 * unlike the masked footprint used when emitting nodes. */
                if (((flags & TRIAL_OBJECT_DETAIL_MASK) && flags != TRIAL_FOOTPRINT_FULL) ||
                    (flags & TRIAL_OBJECT_ACTION_MASK) == TRIAL_OBJECT_SINKING_FLOOR ||
                    (flags & TRIAL_OBJECT_ACTION_MASK) == TRIAL_OBJECT_BREAKING_FLOOR)
                    count++;
            }
            cell++;
        }
    }
    return count;
}
