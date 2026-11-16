#include "graphics.h"

void ClearGameVram(void)
{
    RECT rectangle;

    SetDispMask(0);
    DrawSync(0);
    rectangle.x = 0;
    rectangle.y = 0;
    rectangle.w = 960;
    rectangle.h = 512;
    ClearImage(&rectangle, 0, 0, 0);
    DrawSync(0);
    SetDispMask(1);
}
