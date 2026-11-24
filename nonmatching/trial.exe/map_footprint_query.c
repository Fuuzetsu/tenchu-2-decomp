#include "trial_map.h"

short GetTrialObjectFootprint(int row, int column, short height)
{
    short mask = -1;
    short base = -((TrialMapLayout[row][column].heights >> 8) * 100);
    short model = TrialMapLayout[row][column].object;
    int kind;
    unsigned char rotation;

    if (base < 0 && base < height)
        return 0;
    if (model == 63)
        return mask;
    kind = TrialObjectDefinitions[model].flags & 15;
    rotation = TrialMapLayout[row][column].object_rotation;
    if (kind == 1) {
        mask = ~0x0660;
        if (base != height)
            return 0;
    } else if (kind == 2) {
        mask = rotation == 0 || rotation == 2 ? ~0x0ff0 : ~0x6666;
        if (base != height)
            return 0;
    } else if (kind == 4) {
        mask = rotation == 0 ? ~0x00ff : rotation == 1 ? ~0x3333 :
               rotation == 2 ? ~0xff00 : ~0xcccc;
    }
    return mask;
}
