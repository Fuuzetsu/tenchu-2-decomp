#include "trial_editor.h"

void PackTrialMap(void)
{
    TrialPackedCell *packed = TrialPackedMap;
    TrialMapCell *cell = TrialMapLayout[0];
    int i;

    for (i = 0; i < 1024; i++, cell++, packed++) {
        packed->terrain = cell->terrain | (cell->terrain_rotation << 6);
        packed->object = cell->object | (cell->object_rotation << 6);
    }
}
