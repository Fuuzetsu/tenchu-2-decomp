#include "story_playback.h"
#include "memory.h"

int sprintf(char *destination, const char *format, ...);

int LoadStoryPortrait(char *name)
{
    char path[64];
    RECT rect;
    unsigned long *data;
    GsIMAGE *image;

    sprintf(path, StoryPortraitFormat, StoryEventDirectory, name);
    data = LoadFile(path);
    image = PrepareStoryPaletteImage(data);
    image->py += StoryPortraitSlot * 32;
    image->cy += StoryPortraitSlot;
    rect.x = image->px;
    rect.y = image->py;
    rect.w = image->pw;
    rect.h = image->ph;
    LoadImage(&rect, image->pixel);
    rect.x = image->cx;
    rect.y = image->cy;
    rect.w = image->cw;
    rect.h = image->ch;
    LoadImage(&rect, image->clut);
    InitEffectSprite(&StoryPortraitSprites[StoryPortraitSlot], image, 5);
    DrawSync(0);
    vfree(data);
    StoryPortraitSlot++;
    return 0;
}
