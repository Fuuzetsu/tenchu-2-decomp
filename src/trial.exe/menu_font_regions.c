#include "trial_menu.h"

void *memcpy(void *destination, const void *source, unsigned int bytes);

void SetTrialMenuFontRegions(RECT *regions)
{
    memcpy(TrialMenuFontRegions, regions, sizeof(TrialMenuFontRegions));
}
