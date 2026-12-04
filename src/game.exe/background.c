#include "graphics.h"
#include "memory.h"

GsBG *CreateBackground(GsIMAGE *image)
{
    GsBG *background = valloc(sizeof(*background));
    GsCELL *cell;
    short x, y, index, count;
    short px, py;

    background->attribute = (image->pmode << 24) | 0x08000000;
    background->w = image->pw << (2 - image->pmode);
    background->h = image->ph;
    background->rotate = 0;
    background->x = background->y = 0;
    background->scrollx = background->scrolly = 0;
    background->scalex = background->scaley = SPRITE_UNIT_SCALE;
    background->r = background->g = background->b = TEXTURE_NEUTRAL_COLOR;
    background->mx = background->w / 2;
    background->my = background->h / 2;
    background->map = valloc(sizeof(GsMAP));
    background->map->cellw = background->map->cellh = BACKGROUND_CELL_SIZE;
    background->map->ncellw = background->w / background->map->cellw;
    background->map->ncellh = background->h / background->map->cellh;
    count = background->map->ncellw * background->map->ncellh;
    background->map->base = valloc(count * sizeof(GsCELL));
    background->map->index = valloc(count * sizeof(unsigned short));
    for (y = 0; y < background->map->ncellh; y++) {
        for (x = 0; x < background->map->ncellw; x++) {
            cell = background->map->base;
            index = y * background->map->ncellw + x;
            background->map->index[index] = index;
            cell += index;
            px = image->px + x * (background->map->cellw >> (2 - image->pmode));
            py = image->py + y * background->map->cellh;
            cell->u = (px << (2 - image->pmode)) & (255 >> image->pmode);
            cell->v = py;
            cell->tpage = GetTPage(image->pmode, 0, px, py);
            cell->cba = GetClut(image->cx, image->cy);
            cell->flag = 0;
        }
    }
    return background;
}

void DrawBackground(GsBG *background, short priority)
{
    GsSortBg(background, CurrentOrderingTable, priority);
}

void FreeBackground(GsBG *background)
{
    vfree(background->map->base);
    vfree(background->map->index);
    vfree(background->map);
    vfree(background);
}
