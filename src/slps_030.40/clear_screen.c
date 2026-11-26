#include "boot.h"
#include "graphics.h"

void ClearBootScreen(void)
{
    RECT rectangle;

    SetDispMask(0);
    rectangle.x = 0;
    rectangle.y = 0;
    rectangle.w = 1024;
    rectangle.h = 512;
    ClearImage(&rectangle, 0, 0, 0);
    DrawSync(0);
    SetDispMask(1);
}
