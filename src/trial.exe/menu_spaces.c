#include "trial_menu.h"

void FillTrialMenuSpaces(char *text, int bytes)
{
    int written;

    /* Whole Shift-JIS spaces: an odd positive count writes one extra byte. */
    for (written = 0; written < bytes; written += 2) {
        *text++ = 0x81;
        *text++ = 0x40;
    }
}
