#include "menu.h"

void *memcpy(void *destination, const void *source, unsigned int bytes);

void SetMenuFontRegions(RECT *regions)
{
    memcpy(MenuFontRegions, regions, sizeof(MenuFontRegions));
}
