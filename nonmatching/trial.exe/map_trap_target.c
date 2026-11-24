#include "trial_map.h"

int abs(int value);

short FindTrialTrapTarget(int row, int column, TrialTrapTarget *targets,
                         int count, int switches)
{
    int nearest = 32767, distance, target_row, target_column;
    short i = 0, used = 0, selected;

    for (; i < count; i++) {
        if (targets[i].flags & 1)
            used++;
    }
    i = 0;
    selected = -1;
    for (; i < count; i++) {
        target_row = targets[i].cell >> 8;
        target_column = targets[i].cell & 255;
        distance = abs(column - target_column) + abs(row - target_row);
        if ((count < switches || used == count || !(targets[i].flags & 1)) &&
            distance < nearest) {
            nearest = distance;
            selected = i;
        }
    }
    if (selected >= 0)
        targets[selected].flags |= 1;
    return selected;
}
