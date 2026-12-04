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
    if (LoadedImage.pmode & TIM_HAS_CLUT)
    {
        count = LoadedImage.pmode & TIM_DEPTH_8BIT ? TIM_CLUT_8BIT_COLORS : TIM_CLUT_4BIT_COLORS;
        palette = (short *)LoadedImage.clut;
        for (index = 0; index < count; index++)
            if ((palette[index] & TIM_PIXEL_RGB_MASK) && (palette[index] & TIM_PIXEL_STP))
                break;
        /* One colored STP entry suppresses conversion of the whole palette.
         * Black with STP alone does not satisfy the preceding test. */
        if (index == count)
            for (index = 0; index < count; index++)
            {
                color = palette[index];
                if (color != 0)
                    color |= TIM_PIXEL_STP;
                palette[index] = color;
            }
        rect.x = LoadedImage.cx;
        rect.y = LoadedImage.cy;
        rect.w = LoadedImage.cw;
        rect.h = LoadedImage.ch;
        LoadImage(&rect, LoadedImage.clut);
    }
    LoadedImage.pmode &= TIM_MODE_MASK;
    if (!DeferImageSync)
        DrawSync(0);
    return &LoadedImage;
}
