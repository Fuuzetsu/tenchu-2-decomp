#include "trial_menu.h"

/* Stored offsets relocate with 32-bit address arithmetic, without bounds checks. */
void SelectTrialMenuFontTable(int index)
{
    int *table = (int *)(((unsigned int *)TrialMenuFontArchive)[index] +
                        (unsigned int)TrialMenuFontArchive);
    TrialMenuFontGlyphCount = *table++;
    TrialMenuFontRanges = (TrialMenuFontRange *)table;
}
