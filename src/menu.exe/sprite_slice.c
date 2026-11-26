#include "menu.h"

GsSPRITE *SliceMenuSpriteHorizontal(GsSPRITE *sprite, short divisions, short frame)
{
    MenuHorizontalSlice = *sprite;
    MenuHorizontalSlice.mx = (MenuHorizontalSlice.w /= divisions) / 2;
    MenuHorizontalSlice.u += MenuHorizontalSlice.w * frame;
    return &MenuHorizontalSlice;
}

GsSPRITE *SliceMenuSpriteVertical(GsSPRITE *sprite, short divisions, short frame)
{
    MenuVerticalSlice = *sprite;
    MenuVerticalSlice.my = (MenuVerticalSlice.h /= divisions) / 2;
    MenuVerticalSlice.v += MenuVerticalSlice.h * frame;
    return &MenuVerticalSlice;
}
