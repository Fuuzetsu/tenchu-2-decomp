#include "trial_editor.h"
#include "trial_patrol.h"

short GetTrialPatrolPosition(short placement, short steps, short *column,
                             short *row)
{
    TrialMapPlacement *record = &TrialMapPlacements[placement];
    int x = record->column, z = record->row, i;
    short stationary, facing;
    short movement;

    for (i = 0; i < steps; i++) {
        stationary = record->route[i] >> TRIAL_PATROL_STATIONARY_SHIFT;
        facing = (record->route[i] & TRIAL_PATROL_FACING_MASK) >> TRIAL_PATROL_FACING_SHIFT;
        movement = (unsigned char)(record->route[i] & TRIAL_PATROL_DIRECTION_MASK);
        if (!stationary) {
            if (movement == 0)
                z--;
            else if (movement == 1)
                x++;
            else if (movement == 2)
                z++;
            else if (movement == 3)
                x--;
        }
        if (!stationary)
            facing = movement;
    }
    *column = x;
    *row = z;
    /* As in the original, no facing is assigned when steps is nonpositive. */
    return facing;
}
