#include "menu_font.h"

/* The original reserves 144 stack bytes; this draft needs 64. */
void SelectMenuFont(short font)
{
    RECT region;
    /* Transparent index zero; every drawn pixel uses full white with STP set. */
    unsigned short palette[16] = {
        0, 0xffff, 0xffff, 0xffff, 0xffff, 0xffff, 0xffff, 0xffff,
        0xffff, 0xffff, 0xffff, 0xffff, 0xffff, 0xffff, 0xffff, 0xffff
    };

    if (MenuFontSprite)
        MenuFontSprite = 0;
    MenuSelectedFont = font;
    if (font >= 0) {
        MenuFontSprite = &MenuFontDefaultSprite;
        MenuFontSprite->r = 128;
        MenuFontSprite->g = 128;
        MenuFontSprite->b = 128;
        region.x = 960;
        region.y = 255;
        region.w = 16;
        region.h = 1;
        LoadImage(&region, (unsigned long *)palette);
        DrawSync(0);
    }
}
