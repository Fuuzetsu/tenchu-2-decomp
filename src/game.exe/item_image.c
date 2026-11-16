#include "item.h"

GsIMAGE *PrepareItemImage(unsigned long *data)
{
    short count, index;
    short *palette;
    int color;

    GsGetTimInfo(data + 1, &ItemImage);
    if (ItemImage.pmode & 8) {
        count = ItemImage.pmode & 1 ? 256 : 16;
        palette = (short *)ItemImage.clut;
        for (index = 0; index < count; index++)
            if ((palette[index] & 0x7fff) && (palette[index] & 0x8000))
                break;
        if (index == count)
            for (index = 0; index < count; index++) {
                color = palette[index];
                if (color != 0)
                    color |= 0x8000;
                palette[index] = color;
            }
    }
    ItemImage.pmode &= 3;
    return &ItemImage;
}
