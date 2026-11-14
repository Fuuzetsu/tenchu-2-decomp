#include "executable.h"
#include "graphics.h"
#include "file.h"
#include "memory.h"

void ShowLoadingScreen(void)
{
    RECT rect;
    unsigned long *data;
    GsSPRITE *sprite;
    int index;

    SetDispMask(0);
    BackgroundRed = BackgroundGreen = BackgroundBlue = 0;
    rect.x = 0;
    rect.y = 0;
    rect.w = 1024;
    rect.h = 512;
    ClearImage(&rect, 0, 0, 0);
    DrawSync(0);
    data = LoadFile(LoadingImagePath);
    sprite = CreateSprite(LoadTimImage(data));
    vfree(data);
    sprite->y = 88;
    sprite->h /= 9;
    sprite->my = sprite->h >> 1;
    for (index = 0; index < 9; index++)
    {
        sprite->x = index * 20 - 80;
        DrawSprite(sprite, 0);
        sprite->v += sprite->h;
    }
    PresentFrame(0);
    GsSwapDispBuff();
    FreeSprite(sprite);
    SetDispMask(1);
}
