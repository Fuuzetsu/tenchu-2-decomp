#include "trial_map.h"

int CountTrialTerrainNodes(void)
{
    TrialMapCell *cell = &TrialMapLayout[0][0];
    int row, column, count = 0;
    short flags;

    for (row = 0; row < 32; row++) {
        for (column = 0; column < 32; column++) {
            if (cell->action & 0x30)
                count += 3;
            else if (cell->action & 0x88)
                count += 2;
            else
                count++;
            if (cell->object != 63) {
                flags = TrialObjectDefinitions[cell->object].flags;
                if (((flags & 15) && flags != 3) ||
                    (flags & 0xf000) == 0x1000 || (flags & 0xf000) == 0x2000)
                    count++;
            }
            cell++;
        }
    }
    return count;
}
