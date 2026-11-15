#include "graphics.h"
#include "gpu_packets.h"

void *memset(void *destination, int value, unsigned int size);

void InitEffectSprite(GsSPRITE *sprite, GsIMAGE *image, int blend)
{
    sprite->attribute = (image->pmode << 24) | (blend << 28);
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
    sprite->scalex = sprite->scaley = 4096;
    sprite->r = sprite->g = sprite->b = 128;
}

void InitEffectGouraudQuad(POLY_GT4 *quad, GsIMAGE *image, int blend)
{
    short shift;
    short u;
    unsigned char v;

    memset(quad, 0, sizeof(*quad));
    shift = 2 - image->pmode;
    u = (image->px << 2) & ((1 << (8 - image->pmode)) - 1);
    v = image->py;
    setUV4(quad, u, v, u + (image->pw << shift) - 1, v,
           u, image->ph + v - 1,
           u + (image->pw << shift) - 1, image->ph + v - 1);
    quad->tpage = getTPage(image->pmode, blend, image->px, image->py);
    quad->clut = getClut(image->cx, image->cy);
    setRGB0(quad, 128, 128, 128);
    setRGB1(quad, 128, 128, 128);
    setRGB2(quad, 128, 128, 128);
    setRGB3(quad, 128, 128, 128);
}

void InitEffectFlatQuad(POLY_FT4 *quad, GsIMAGE *image, int blend)
{
    short shift;
    short u;
    unsigned char v;

    memset(quad, 0, sizeof(*quad));
    shift = 2 - image->pmode;
    u = (image->px << 2) & ((1 << (8 - image->pmode)) - 1);
    v = image->py;
    setUV4(quad, u, v, u + (image->pw << shift) - 1, v,
           u, image->ph + v - 1,
           u + (image->pw << shift) - 1, image->ph + v - 1);
    quad->tpage = getTPage(image->pmode, blend, image->px, image->py);
    quad->clut = getClut(image->cx, image->cy);
    setRGB0(quad, 128, 128, 128);
}
