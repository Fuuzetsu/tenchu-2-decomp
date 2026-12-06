#include "trial_map.h"

/* Set bits mark the cell subdivisions left uncovered by the object. */
short GetTrialObjectFootprint(int row, int column, short height)
{
    short mask = -1;
    short base = -((TrialMapLayout[row][column].heights >> 8) * 100);
    short model = TrialMapLayout[row][column].object;
    short kind;
    unsigned char rotation;

    if (base < 0 && base < height)
        return 0;
    if (model == TRIAL_MAP_NO_OBJECT)
        return mask;
    kind = TrialObjectDefinitions[model].flags & TRIAL_OBJECT_DETAIL_MASK;
    rotation = TrialMapLayout[row][column].object_rotation;
    if (kind == TRIAL_FOOTPRINT_CENTER) {
        mask = ~0x0660;
        if (base != height)
            return 0;
    } else if (kind == TRIAL_FOOTPRINT_STRIP) {
        mask = rotation == 0 || rotation == 2 ? ~0x0ff0 : ~0x6666;
        if (base != height)
            return 0;
    } else if (kind == TRIAL_FOOTPRINT_HALF) {
        if (rotation == 0)
            mask = ~0x00ff;
        else if (rotation == 1)
            mask = ~0x3333;
        else if (rotation == 2)
            mask = (short)~0xff00;
        else
            mask = (short)~0xcccc;
    }
    return mask;
}
