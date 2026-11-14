#include "graphics.h"

GsIMAGE *LoadTimImage(unsigned long *data)
{
    RECT rect;
    short count;
    short index;
    short *palette;
    int color;

    GsGetTimInfo(data + 1, &LoadedImage);
    rect.x = LoadedImage.px;
    rect.y = LoadedImage.py;
    rect.w = LoadedImage.pw;
    rect.h = LoadedImage.ph;
    LoadImage(&rect, LoadedImage.pixel);
    if (LoadedImage.pmode & 8)
    {
        count = LoadedImage.pmode & 1 ? 256 : 16;
        palette = (short *)LoadedImage.clut;
        for (index = 0; index < count; index++)
            if ((palette[index] & 0x7fff) && (palette[index] & 0x8000))
                break;
        if (index == count)
            for (index = 0; index < count; index++)
            {
                color = palette[index];
                if (color != 0)
                    color |= 0x8000;
                palette[index] = color;
            }
        rect.x = LoadedImage.cx;
        rect.y = LoadedImage.cy;
        rect.w = LoadedImage.cw;
        rect.h = LoadedImage.ch;
        LoadImage(&rect, LoadedImage.clut);
    }
    LoadedImage.pmode &= 3;
    if (!DeferImageSync)
        DrawSync(0);
    return &LoadedImage;
}
