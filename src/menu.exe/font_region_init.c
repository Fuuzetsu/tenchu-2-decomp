#include "menu_font.h"

void InitMenuFontRegions(void)
{
    RECT *region;

    MenuFontRegions[0].x = 960;
    MenuFontRegions[0].y = 0;
    MenuFontRegions[0].w = 64;
    MenuFontRegions[0].h = 128;
    region = &MenuFontRegions[1];
    region->x = 960;
    region->y = 128;
    region->w = 64;
    region->h = 128;
}
