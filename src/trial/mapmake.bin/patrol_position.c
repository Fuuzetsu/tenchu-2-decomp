#include "trial_editor.h"

short GetTrialPatrolPosition(short placement, short steps, short *column,
                             short *row)
{
    TrialMapPlacement *record = &TrialMapPlacements[placement];
    int x = record->column, z = record->row, i;
    short wait, facing;
    short movement;

    for (i = 0; i < steps; i++) {
        wait = record->route[i] >> 7;
        facing = (record->route[i] & 12) >> 2;
        movement = (unsigned char)(record->route[i] & 3);
        if (!wait) {
            if (movement == 0)
                z--;
            else if (movement == 1)
                x++;
            else if (movement == 2)
                z++;
            else if (movement == 3)
                x--;
        }
        if (!wait)
            facing = movement;
    }
    *column = x;
    *row = z;
    /* As in the original, no facing is assigned when steps is nonpositive. */
    return facing;
}
