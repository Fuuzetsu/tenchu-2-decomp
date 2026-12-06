#include "trial_editor.h"

void PackTrialMap(void)
{
    TrialPackedCell *packed = TrialPackedMap;
    TrialMapCell *cell = TrialMapLayout[0];
    int i;

    for (i = 0; i < TRIAL_MAP_ROWS * TRIAL_MAP_COLUMNS; i++, cell++, packed++) {
        /* Packing does not mask either input before the byte assignment. */
        packed->terrain = cell->terrain | (cell->terrain_rotation << TRIAL_MAP_ROTATION_SHIFT);
        packed->object = cell->object | (cell->object_rotation << TRIAL_MAP_ROTATION_SHIFT);
    }
}
