#include "story_playback.h"
#include "memory.h"
#include "effect.h"

int sprintf(char *destination, const char *format, ...);

GsSPRITE *LoadStorySprite(char *name, short scale)
{
    char path[64];
    RECT rect;
    unsigned long *data;
    GsIMAGE *image;
    GsSPRITE *sprite;

    if (name) {
        sprintf(path, StorySpriteFormat, StoryEventDirectory, name);
        data = LoadFile(path);
        image = PrepareStoryPaletteImage(data);
        image->px += StorySpriteOrigins[StorySpriteSlot][0];
        image->py += StorySpriteOrigins[StorySpriteSlot][1];
        image->cx += StorySpriteOrigins[StorySpriteSlot][0];
        image->cy += StorySpriteOrigins[StorySpriteSlot][1];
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
        vfree(data);
        DrawSync(0);
        InitEffectSprite(&StorySprites[StorySpriteSlot], image, 5);
    } else {
        StorySprites[StorySpriteSlot] = FlameSprites[4];
    }
    sprite = &StorySprites[StorySpriteSlot];
    sprite->scalex = scale;
    sprite->scaley = scale;
    StorySpriteSlot--;
    return sprite;
}
