#include "graphics.h"
#include "save_menu.h"

void ClearSaveScreen(void)
{
    RECT rectangle;

    SetDispMask(0);
    rectangle.x = 0;
    rectangle.y = 0;
    /* Retail leaves the rightmost 64 VRAM columns untouched. */
    rectangle.w = 960;
    rectangle.h = 512;
    ClearImage(&rectangle, 0, 0, 0);
    DrawSync(0);
    SetDispMask(1);
}
