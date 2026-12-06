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
        mask = ~TRIAL_FOOTPRINT_CENTER_MASK;
        if (base != height)
            return 0;
    } else if (kind == TRIAL_FOOTPRINT_STRIP) {
        mask = rotation == 0 || rotation == 2 ?
            ~TRIAL_FOOTPRINT_X_STRIP_MASK : ~TRIAL_FOOTPRINT_Z_STRIP_MASK;
        if (base != height)
            return 0;
    } else if (kind == TRIAL_FOOTPRINT_HALF) {
        if (rotation == 0)
            mask = ~TRIAL_FOOTPRINT_LOW_Z_MASK;
        else if (rotation == 1)
            mask = ~TRIAL_FOOTPRINT_LOW_X_MASK;
        else if (rotation == 2)
            mask = (short)~TRIAL_FOOTPRINT_HIGH_Z_MASK;
        else
            mask = (short)~TRIAL_FOOTPRINT_HIGH_X_MASK;
    }
    return mask;
}
