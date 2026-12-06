#include "trial_editor.h"
#include "trial_patrol.h"

void ValidateTrialPatrols(void)
{
    int placement, step, x, z, direction;
    TrialMapPlacement *record;

    /* Slot zero and the initial route command are deliberately skipped. */
    for (placement = 1; placement < TRIAL_MAP_PLACEMENT_COUNT; placement++) {
        record = &TrialMapPlacements[placement];
        if (record->kind == TRIAL_PLACEMENT_UNUSED)
            continue;
        x = record->column;
        z = record->row;
        for (step = 1; step < record->route_count; step++) {
            if (!(record->route[step] >> TRIAL_PATROL_STATIONARY_SHIFT)) {
                direction = record->route[step] & TRIAL_PATROL_DIRECTION_MASK;
                if (CanTrialPatrolStep(direction, x, z)) {
                    if (direction == 0)
                        z--;
                    else if (direction == 1)
                        x++;
                    else if (direction == 2)
                        z++;
                    else if (direction == 3)
                        x--;
                } else {
                    record->route_count = step;
                    break;
                }
            }
        }
    }
}
