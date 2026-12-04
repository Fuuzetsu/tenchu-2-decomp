#include "graphics.h"
#include "memory.h"

GsSPRITE *CreateSprite(GsIMAGE *image)
{
    GsSPRITE *sprite = valloc(sizeof(*sprite));

    sprite->attribute = image->pmode << 24;
    sprite->w = image->pw << (2 - image->pmode);
    sprite->h = image->ph;
    sprite->tpage = GetTPage(image->pmode, 0, image->px, image->py);
    sprite->u = (image->px & 63) << (2 - image->pmode);
    sprite->v = image->py;
    sprite->cx = image->cx;
    sprite->cy = image->cy;
    sprite->mx = sprite->w >> 1;
    sprite->my = sprite->h >> 1;
    sprite->x = sprite->y = sprite->rotate = 0;
    sprite->scalex = sprite->scaley = SPRITE_UNIT_SCALE;
    sprite->r = sprite->g = sprite->b = TEXTURE_NEUTRAL_COLOR;
    return sprite;
}

void DrawSprite(GsSPRITE *sprite, short priority)
{
    GsSortSprite(sprite, CurrentOrderingTable, priority);
}

void FreeSprite(GsSPRITE *sprite)
{
    vfree(sprite);
}
