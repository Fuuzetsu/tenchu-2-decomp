#include "gpu_packets.h"
#include "memory.h"
#include "menu.h"

void DrawRecordNumbers(char *text, short x, short y)
{
    short base_u, base_v;
    short index;
    int column, row;

    if (!text) {
        if (RecordNumberSprite) {
            vfree(RecordNumberSprite);
            RecordNumberSprite = 0;
            return;
        }
        RecordNumberSprite = CreateSprite(LoadTimImage(OptionsFontData));
        RecordNumberSprite->mx = (RecordNumberSprite->w >>= 4) >> 1;
        RecordNumberSprite->my = (RecordNumberSprite->h >>= 3) >> 1;
        SetPolyFT4(&RecordNumberQuad);
        RecordNumberQuad.clut = GetClut(RecordNumberSprite->cx, RecordNumberSprite->cy);
        RecordNumberQuad.tpage = RecordNumberSprite->tpage;
        setRGB0(&RecordNumberQuad, 128, 128, 128);
        /* Initialization falls through to the original read through null text. */
    }
    base_u = RecordNumberSprite->u;
    base_v = RecordNumberSprite->v;
    for (index = 0; text[index]; index++) {
        column = text[index] & 15;
        row = (unsigned char)text[index] >> 4;
        setXYWH(&RecordNumberQuad, x, y, 16, 16);
        RecordNumberQuad.u0 = base_u + column * RecordNumberSprite->w;
        RecordNumberQuad.v0 = base_v + row * RecordNumberSprite->h;
        RecordNumberQuad.u1 = base_u + column * RecordNumberSprite->w + RecordNumberSprite->w;
        RecordNumberQuad.v1 = base_v + row * RecordNumberSprite->h;
        RecordNumberQuad.u2 = base_u + column * RecordNumberSprite->w;
        RecordNumberQuad.v2 = base_v + row * RecordNumberSprite->h + RecordNumberSprite->h;
        RecordNumberQuad.u3 = base_u + column * RecordNumberSprite->w + RecordNumberSprite->w;
        RecordNumberQuad.v3 = base_v + row * RecordNumberSprite->h + RecordNumberSprite->h;
        GsSortPoly(&RecordNumberQuad, CurrentOrderingTable, 1);
        x += 7;
    }
}
