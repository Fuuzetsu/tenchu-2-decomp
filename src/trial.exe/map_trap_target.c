#include "trial_map.h"

int abs(int value);

short FindTrialTrapTarget(int row, int column, TrialTrapTarget *targets,
                         int count, int switches)
{
    int nearest = 32767, distance, target_row, target_column;
    short i = 0, used = 0, selected;

    for (; i < count; i++) {
        if (targets[i].flags & TRIAL_TRAP_TARGET_SELECTED)
            used++;
    }
    i = 0;
    selected = -1;
    for (; i < count; i++) {
        target_row = targets[i].cell >> 8;
        target_column = targets[i].cell & 255;
        distance = abs(column - target_column) + abs(row - target_row);
        /* Reuse targets when switches outnumber them, or all were chosen. */
        if (count < switches || used == count) {
            if (distance < nearest) {
                nearest = distance;
                selected = i;
            }
        } else if (!(targets[i].flags & TRIAL_TRAP_TARGET_SELECTED)) {
            if (distance < nearest) {
                nearest = distance;
                selected = i;
            }
        }
    }
    if (selected >= 0)
        targets[selected].flags |= TRIAL_TRAP_TARGET_SELECTED;
    return selected;
}
