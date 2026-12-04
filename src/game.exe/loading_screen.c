#include "executable.h"
#include "graphics.h"
#include "file.h"
#include "memory.h"

enum {
    LOADING_SLICE_COUNT = 9,
    LOADING_SLICE_SPACING = 20,
    LOADING_X_CENTER_OFFSET = 80,
    LOADING_Y = 88
};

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
    sprite->y = LOADING_Y;
    sprite->h /= LOADING_SLICE_COUNT;
    sprite->my = sprite->h >> 1;
    for (index = 0; index < LOADING_SLICE_COUNT; index++)
    {
        sprite->x = index * LOADING_SLICE_SPACING - LOADING_X_CENTER_OFFSET;
        DrawSprite(sprite, 0);
        sprite->v += sprite->h;
    }
    PresentFrame(0);
    GsSwapDispBuff();
    FreeSprite(sprite);
    SetDispMask(1);
}
