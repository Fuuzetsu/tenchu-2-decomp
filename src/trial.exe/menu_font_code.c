#include "trial_menu.h"

unsigned short GetTrialMenuFontCode(int index)
{
    TrialMenuFontRange *range = TrialMenuFontRanges;
    int total = 0;
    unsigned short code;

    while (index >= total) {
        total += range->count;
        range++;
    }
    range--;
    total -= range->count;
    code = (range->code >> 8) | ((range->code & 255) << 8);
    code += index - total;
    return (code >> 8) | ((code & 255) << 8);
}
